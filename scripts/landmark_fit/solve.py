# /// script
# dependencies = ["numpy", "scipy", "opencv-python-headless"]
# ///
"""Landmark fit: solve each photo's camera and per-part corrections from marked photo points.

  uv run scripts/landmark_fit/solve.py spot/web/data/<model> scripts/landmark_fit/<model>
  (EXPORT=cams.json writes exact cameras for spot/comparisons.json; KW=10000 holds lens distortion at 0)

<model>/points.py names the model's 3D landmarks (Blender coordinates, from nodes.py
bounds); <model>/obs.py gives their pixels in each photo, read from grid.py crops.
"""
import json, os, sys, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, sys.argv[2])
from points import MODEL
from obs import OBS, VIEWS
import obs as _obs
TOP = getattr(_obs, 'TOP', None)
W, H = 1400, 1050
DATA = sys.argv[1]
GROUPS = {'desk': 'desk', 'caster': 'desk', 'kb': 'kb', 'blue': 'blue', 'dsp': 'dsp', 'badge': 'badge', 'prn': 'prn'}
group = lambda n: GROUPS.get(n.split()[0], 'desk')
SOLVE = ['kb', 'blue', 'dsp', 'badge', 'prn']
DESK_Z = os.environ.get('DESK_Z', '1') == '1'  # fit the desk's height (z scale about the floor)
centre = {g: np.mean([MODEL[n] for n in MODEL if group(n) == g], 0) for g in SOLVE}
views = list(OBS)
cams0 = {}
for v in views:
    W, H = VIEWS[v]['size']
    if VIEWS[v].get('camera'):
        c = json.load(open(VIEWS[v]['camera']))
        pos = np.array(c['position']); f = np.array(c['target']) - pos; f /= np.linalg.norm(f)
        r = np.cross(f, c['up']); r /= np.linalg.norm(r); u = np.cross(r, f)
        cams0[v] = dict(pos=pos, Rm=np.stack([r, u, f]), fp=(H / 2) / np.tan(np.radians(c['fov_vertical_deg']) / 2),
                        c0=np.array([W / 2 - c['shift'][0] * W, H / 2 + c['shift'][1] * W]), size=(W, H))
    else:  # start from a perspective-n-point solve with a normal lens guess
        import cv2
        names = list(OBS[v]); obj = np.array([MODEL[n] for n in names], float); img = np.array([OBS[v][n] for n in names], float)
        K = np.array([[1.2 * W, 0, W / 2], [0, 1.2 * W, H / 2], [0, 0, 1.]])
        ok, rv, tv = cv2.solvePnP(obj, img, K, None, flags=cv2.SOLVEPNP_SQPNP)
        Rcv = cv2.Rodrigues(rv)[0]
        cams0[v] = dict(pos=(-Rcv.T @ tv).ravel(), Rm=np.stack([Rcv[0], -Rcv[1], Rcv[2]]), fp=1.2 * W, c0=np.array([W / 2, H / 2]), size=(W, H))
import os; KW = float(os.environ.get("KW", 40))
NC = 8  # rotvec 3, pos 3, log focal 1, k1 1
def unpack(x):
    cams = {}
    for i, v in enumerate(views):
        p = x[i * NC:(i + 1) * NC]; c0 = cams0[v]
        cams[v] = (R.from_rotvec(p[:3]).as_matrix() @ c0['Rm'], c0['pos'] + p[3:6], c0['fp'] * np.exp(p[6]), p[7], c0['c0'])
    parts = {}; o = len(views) * NC
    for g in SOLVE:
        parts[g] = (x[o:o + 3], np.exp(x[o + 3:o + 6])); o += 6
    parts['_deskz'] = np.exp(x[o]) if DESK_Z else 1.0
    return cams, parts
def world(n, parts):
    g = group(n); p = np.array(MODEL[n], float)
    p[2] *= parts.get('_deskz', 1.0)  # the whole console scales in height with the desk
    if g in parts:
        t, s = parts[g]; p = centre[g] + (p - centre[g]) * s + t
    return p
def proj(cam, P):
    Rm, pos, fp, k1, c0 = cam
    d = Rm @ (P - pos); xn, yn = d[0] / d[2], d[1] / d[2]; s = 1 + k1 * (xn * xn + yn * yn)
    return np.array([c0[0] + fp * xn * s, c0[1] - fp * yn * s])
def resid(x, reg):
    cams, parts = unpack(x); r = []
    for v in views:
        for n, uv in OBS[v].items():
            r.extend(proj(cams[v], world(n, parts)) - uv)
    o = len(views) * NC
    if TOP:  # published overall height, as a soft constraint: one sigma costs like 5 px
        r.append(5 * (world('badge TL', parts)[2] - TOP[0]) / TOP[1])
    r.append(reg * 30 * x[o + 6 * len(SOLVE)])  # desk height: 10% costs like 3 px
    for k in range(len(SOLVE)):
        r.extend(reg * 200 * x[o + 6 * k:o + 6 * k + 3])   # shift: 1 cm costs like 2 px
        r.extend(reg * 30 * x[o + 6 * k + 3:o + 6 * k + 6])  # scale: 10% costs like 3 px
    for i in range(len(views)): r.append(KW * x[i * NC + 7])  # k1 near zero unless needed
    return np.array(r)
x0 = np.zeros(len(views) * NC + 6 * len(SOLVE) + 1)
def report(x, title):
    cams, parts = unpack(x); print(f'== {title}')
    for v in views:
        e = [np.hypot(*(proj(cams[v], world(n, parts)) - uv)) for n, uv in OBS[v].items()]
        print(f'  {v}: mean {np.mean(e):.1f} px, max {np.max(e):.1f} px ({list(OBS[v])[int(np.argmax(e))]})')
    return cams, parts
report(x0, 'current model, current cameras')
# 1) cameras only (parts fixed): what the model's errors look like with the best cameras
NCAM = len(views) * NC
def cam_only(y):
    z = x0.copy(); z[:NCAM] = y; return z
s1 = least_squares(lambda y: resid(cam_only(y), 1.0), x0[:NCAM], loss='soft_l1', f_scale=8)
x1 = cam_only(s1.x); report(x1, 'refitted cameras, model unchanged')
s2 = least_squares(lambda x: resid(x, 1.0), x1, loss='soft_l1', f_scale=8)
cams, parts = report(s2.x, 'refitted cameras + part corrections')
print('part corrections (shift m, scale):')
print(f'  desk height scale {parts["_deskz"]:.3f}')
for g, (t, s) in [(g, parts[g]) for g in SOLVE]:
    print(f'  {g:6s} shift x {t[0]:+.3f} y {t[1]:+.3f} z {t[2]:+.3f}   scale x {s[0]:.2f} y {s[1]:.2f} z {s[2]:.2f}')
for v in views:
    Rm, pos, fp, k1, c0 = cams[v]
    print(f'  cam {v}: pos {np.round(pos,3)}, vfov {np.degrees(2*np.arctan(cams0[v]["size"][1]/2/fp)):.1f}, k1 {k1:+.3f}')
for v in views:
    print('  residuals', v, ' '.join(f"{n}:{(proj(cams[v], world(n, parts)) - uv).round().astype(int).tolist()}" for n, uv in OBS[v].items()))
import pathlib; OUT = pathlib.Path('work/landmark_fit') / pathlib.Path(sys.argv[2]).name; OUT.mkdir(parents=True, exist_ok=True)
np.save(OUT / 'solution.npy', s2.x)
if os.environ.get('EXPORT'):
    out = {}
    for i, v in enumerate(views):
        Rm, pos, fp, k1, c0 = cams[v]
        out[v] = {'position': pos.round(5).tolist(), 'target': (pos + Rm[2]).round(5).tolist(), 'up': Rm[1].round(5).tolist(),
                  'fov_vertical_deg': round(float(np.degrees(2 * np.arctan(cams0[v]['size'][1] / 2 / fp))), 4),
                  'shift': [round(float((cams0[v]['size'][0] / 2 - c0[0]) / max(cams0[v]['size'])), 5),
                            round(float((c0[1] - cams0[v]['size'][1] / 2) / max(cams0[v]['size'])), 5)]}
    json.dump(out, open(os.environ['EXPORT'], 'w'), indent=1)
