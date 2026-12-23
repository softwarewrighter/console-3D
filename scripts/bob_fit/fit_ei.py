# /// script
# dependencies = ["numpy", "scipy", "opencv-python-headless"]
# ///
"""Automated photo fit of the TRS-80 expansion interface (trs80_ei.pipe) with bob.
Usage: CAMS=cameras.json uv run scripts/bob_fit/fit_ei.py [out_dir]   (writes start/fit overlays, fit.json, log)"""
import json, sys, time, os, numpy as np
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitlib as fl
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get('REPO', '/Users/mike/github/softwarewrighter/console-3D')
CAMS = json.load(open(os.environ['CAMS']))  # solved cameras: scripts/landmark_fit/trs80/run.py EXPORT_STAGE=cameras
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
PIPE = os.path.join(HERE, 'trs80_ei.pipe'); KB = os.path.join(HERE, 'trs80_keyboard.pipe')
PHOTOS = {'rama': (f'{REPO}/references/licensed/trs80-rama.jpg', (2400, 1600)),
          'flominator': (f'{REPO}/spot/web/data/trs80/flominator-photo.jpg', (1068, 941)),
          'jueden': (f'{REPO}/spot/web/data/trs80/jueden-photo.jpg', (1400, 1042))}
P0 = fl.read_pipe_defaults(PIPE)
PART = {n: i for i, n in enumerate(['case', 'base', 'vents', 'plinthL', 'plinthR', 'openL', 'hole', 'openC', 'badge', 'sideA', 'sideB'])}
KEEP_ABOVE = (PART['plinthL'], PART['plinthR'])
INNER = (PART['case'], PART['base'])
# step sizes (one optimiser unit) and hard bounds
SCALE = {k: .005 for k in P0}; SCALE.update({'W': .004, 'D': .01, 'HR': .001, 'SH': .004, 'ST': .003, 'RR': .004})
BOUNDS = {'XC': (-.03, .03), 'YF': (-.08, 0), 'W': (.40, .45), 'D': (.17, .24), 'Z0': (.005, .03), 'ZT': (.07, .12),
          'RR': (.002, .045), 'SH': (.003, .05), 'ST': (0, .03), 'SY0': (0, .14), 'SY1': (.05, .24), 'HR': (.002, .007)}
STAGES = [('case box and offset', ['XC', 'YF', 'W', 'D', 'Z0', 'ZT']),
          ('rounded edge, vents, monitor plinth', ['RR', 'VX0', 'VX1', 'PX0', 'PX1', 'GX0', 'GX1', 'SY0', 'SY1', 'SH', 'ST']),
          ('front openings, badge, end covers', ['LX0', 'LX1', 'LZ0', 'LZ1', 'HX', 'HZ', 'HR', 'CX0', 'CX1', 'CZ0', 'CZ1',
                                                 'BX0', 'BX1', 'BZ0', 'BZ1', 'SA0', 'SA1', 'SB0', 'SB1', 'SZ0', 'SZ1'])]
PRIOR = .03  # px per (step unit)^2: keeps unconstrained parameters at the model's values
# loose starting points only (the user's rough side sketch): no prior pull
NO_PRIOR = {'RR', 'PX0', 'PX1', 'GX0', 'GX1', 'SY0', 'SY1', 'SH', 'ST'}

def valid(p):
    for k, (lo, hi) in BOUNDS.items():
        if not lo <= p[k] <= hi: return False
    pairs = [('VX0', 'VX1'), ('LX0', 'LX1'), ('LZ0', 'LZ1'), ('CX0', 'CX1'), ('CZ0', 'CZ1'), ('BX0', 'BX1'), ('BZ0', 'BZ1'),
             ('SA0', 'SA1'), ('SB0', 'SB1'), ('SZ0', 'SZ1'), ('SA1', 'SB0'), ('SY0', 'SY1')]
    if any(p[a] + .004 > p[b] for a, b in pairs): return False
    fz = p['ZT'] - p['RR']  # top of the flat front face
    if not (p['LZ0'] > p['Z0'] and p['CZ0'] > p['Z0'] and p['BZ0'] > p['Z0'] and max(p['LZ1'], p['CZ1']) < fz and p['BZ1'] < p['ZT'] and fz > p['Z0'] + .03): return False
    if not (-p['W'] / 2 <= p['PX0'] < p['GX0'] - .01 and p['GX0'] + 1e-4 <= p['GX1'] < p['PX1'] - .01 and p['PX1'] <= p['W'] / 2): return False
    if p['SY0'] < p['RR'] or p['SY1'] > p['D'] or p['SY1'] - p['SY0'] < 2 * p['ST'] + .02: return False
    return True

def make_views():
    kb = fl.build(KB, {}, offset=(0, -.3375, 0))
    parts0 = fl.build(PIPE, P0); views = {}
    for v, (path, size) in PHOTOS.items():
        cam = fl.Camera(CAMS[v], size)
        import cv2; h, w = cv2.imread(path, cv2.IMREAD_GRAYSCALE).shape
        assert (w, h) == size, f'{v}: photo {w}x{h} vs camera {size}'
        uv = np.concatenate([cam.project(P)[0] for polys in parts0.values() for P in polys])
        m = int(.08 * (uv[:, 0].max() - uv[:, 0].min()))
        x0, y0 = np.maximum(uv.min(0) - m, 0).astype(int); x1, y1 = np.minimum(uv.max(0) + m, size).astype(int)
        views[v] = fl.View(v, path, CAMS[v], (x0, y0, x1, y1), occluders=list(kb.values()), blur=7 if w > 2000 else 5)
        views[v].px_per_mm = (cam.project(np.array([[.212, -.035, .05]]))[0] - cam.project(np.array([[-.212, -.035, .05]]))[0])[0, 0] / 424
    return views

def evaluate(views, p, detail=False):
    parts = fl.build(PIPE, p); per = {}
    for v, view in views.items():
        idm, up = view.render(parts, PART); idm = fl.hide_tops(idm, up, KEEP_ABOVE)
        s, d = fl.score_view(view, idm, up, KEEP_ABOVE, INNER)
        per[v] = (s, d, idm)
    tot = np.mean([per[v][0] / views[v].px_per_mm * 2 for v in per])  # normalised to 2 px per mm
    return (tot, per) if detail else tot

if __name__ == '__main__':
    t0 = time.time(); views = make_views(); log = open(os.path.join(OUT, 'log.txt'), 'w')
    def say(s): print(s); log.write(s + '\n'); log.flush()
    say(f'views ready in {time.time()-t0:.1f} s: ' + ', '.join(f'{v} roi {w.roi} {w.px_per_mm:.2f} px/mm' for v, w in views.items()))
    t = time.time(); s0, per0 = evaluate(views, P0, True); say(f'start {s0:.3f}  ' + '  '.join(f'{v} {per0[v][0]:.2f} px' for v in per0) + f'  ({(time.time()-t)*1000:.0f} ms/eval)')
    for v, w in views.items(): fl.overlay(w, per0[v][2], os.path.join(OUT, f'start-{v}.jpg'), KEEP_ABOVE)
    p = dict(P0); total_evals = 0
    if os.environ.get('START'): p.update(json.load(open(os.environ['START'])))
    stages = [STAGES[int(i)] for i in os.environ.get('STAGES', '012')]
    for name, keys in stages:
        t = time.time(); n = [0]; base = dict(p)
        def obj(x):
            n[0] += 1; q = dict(base); q.update({k: base[k] + x[i] * SCALE[k] for i, k in enumerate(keys)})
            if not valid(q): return 1e3
            try: s = evaluate(views, q)
            except RuntimeError: return 1e3
            return s + PRIOR * sum(((q[k] - P0[k]) / SCALE[k]) ** 2 for k in keys if k not in NO_PRIOR)
        res = minimize(obj, np.zeros(len(keys)), method='Powell', options={'xtol': .05, 'ftol': 1e-4, 'maxfev': 60 * len(keys)})
        p.update({k: base[k] + res.x[i] * SCALE[k] for i, k in enumerate(keys)}); total_evals += n[0]
        s, per = evaluate(views, p, True)
        say(f'stage "{name}": {s:.3f} after {n[0]} builds in {time.time()-t:.0f} s  ' + '  '.join(f'{v} {per[v][0]:.2f}' for v in per))
        json.dump(p, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
    s1, per1 = evaluate(views, p, True)
    for v, w in views.items(): fl.overlay(w, per1[v][2], os.path.join(OUT, f'fit-{v}.jpg'), KEEP_ABOVE)
    say(f'end {s1:.3f}  ' + '  '.join(f'{v} {per1[v][0]:.2f} px (fwd {per1[v][1]["fwd"]:.2f} rev {per1[v][1]["rev"]:.2f})' for v in per1) + f'  total {total_evals} builds, {time.time()-t0:.0f} s')
    for k in P0: say(f'  {k:4s} {P0[k]*1000:8.1f} -> {p[k]*1000:8.1f} mm' + ('' if abs(p[k] - P0[k]) < 5e-4 else '   *'))
