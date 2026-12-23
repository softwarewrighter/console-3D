# /// script
# dependencies = ["numpy", "scipy"]
# ///
"""Single-photo metric fit of the IBM 2741 from spot/web/data/2741/front-photo.jpg (step 056).

The photo is the full iPhone 6 Plus frame (29 mm equivalent, Commons original 3264x2448) scaled to
1400x1050, so the focal length is known: 29/43.27 * 1750 = 1173 px. Metric scale comes from two
printed references: the position scale (0..130 at 10 cpi = 330.2 mm; the 2741 manuals give a 13 in
writing line) and the Selectric key pitch (0.75 in = 19.05 mm). The body is left/right symmetric
(each landmark pair shares Y, Z; X mirrored); the top cover's flat top is horizontal (rear seam and
opening front corners share Z); the base trim's bottom is the desk, Z = 0. Everything else
(camera pose, every landmark's X/Y/Z) is solved.

  uv run --no-project --with numpy --with scipy python -I scripts/landmark_fit/2741/fit.py

Pixels were read from grid.py crops (4x) of the photo. Blender convention: X right, Y back, Z up, mm.
"""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R

W, H, F = 1400, 1050, 1173.0
PAIRS = {  # name: (left px, right px)
    'rear seam': ((137, 142), (1302, 140)),          # cover/rear-lid seam meets the outer edge (top plane)
    'opening front': ((199, 368), (1238, 357)),      # carriage opening's front corners at the top surface
    'seam start': ((115, 277.5), (1325, 267)),       # cover side edge leaves the cheek top beside the knob
    'seam knee': ((162.5, 492.5), (1273.75, 483.75)),  # same edge where the sloped face meets the front band
    'seam end': ((225, 562.5), (1216, 560)),         # same edge at the position scale's end
    'cheek front top': ((66, 497), (1377, 497)),     # widest point: the cheek's top-front corner
    'body front bottom': ((97, 962), (1355, 957)),   # cream body front-bottom corner, on the dark trim
    'trim bottom': ((100, 997), (1345, 992)),        # dark base trim front-bottom corner on the desk
}
TOP = ('rear seam', 'opening front')
DESK = ('trim bottom',)
SCALE = ((309, 570), (1129, 568))                  # numerals 0 and 130
ROWS = {'row 0 (1..0)': (((448, 670), (874, 670)), 9), 'row 3 (Z..M)': (((496, 822), (792, 822)), 6)}
PITCH, CHAR = 19.05, 2.54
names = list(PAIRS)
import os
# A27-3002-0 p15: overall 36 1/2 in less desk top 29 in: the cover top stands 7 1/2 in (190.5 mm) above the desk.
ZTOP = None if os.environ.get("NO_ZTOP") else (190.5, 6.0)

def unpack(x):
    rv, t = x[:3], x[3:6]; o = 6
    pts = {}
    ztop = np.exp(x[o]); o += 1  # every height is above the desk: Z = exp(p) rules out the depth-reversed fit
    for n in names:
        X, Y = x[o], x[o + 1]; o += 2
        if n in TOP: Z = ztop
        elif n in DESK: Z = 0.
        else: Z = np.exp(x[o]); o += 1
        pts[n] = (X, Y, Z)
    scx, scz = x[o], np.exp(x[o + 1]); o += 2
    rows = {}
    for k in ROWS: rows[k] = np.array([x[o], x[o + 1], np.exp(x[o + 2])]); o += 3
    f = F * np.exp(x[o])
    return rv, t, pts, (scx, scz), rows, f

def proj(rv, t, f, P):
    c = R.from_rotvec(rv).apply(np.atleast_2d(P)) + t
    return np.stack([W / 2 + f * c[:, 0] / c[:, 2], H / 2 + f * c[:, 1] / c[:, 2]], 1)

def residual(x):
    rv, t, pts, (scx, scz), rows, f = unpack(x); r = []
    for n, (l, rr) in PAIRS.items():
        X, Y, Z = pts[n]
        r.extend((proj(rv, t, f, [(-X, Y, Z), (X, Y, Z)]) - np.array([l, rr])).ravel())
    h = 65 * CHAR
    r.extend((proj(rv, t, f, [(scx - h, 0, scz), (scx + h, 0, scz)]) - np.array(SCALE)).ravel())
    for k, ((a, b), n) in ROWS.items():
        cx, y, z = rows[k]; h = n * PITCH / 2
        r.extend((proj(rv, t, f, [(cx - h, y, z), (cx + h, y, z)]) - np.array([a, b])).ravel())
    r.append(x[-1] * 200)  # focal from EXIF: 1% costs 2 px
    if ZTOP: r.append(2 * (pts["rear seam"][2] - ZTOP[0]) / ZTOP[1])  # IBM height: one sigma costs 2 px
    ROWP = float(os.environ.get("ROWP", 19.05))  # plan row pitch of a Selectric keyboard (assumed = key pitch)
    r.append(2 * ((rows["row 0 (1..0)"][1] - rows["row 3 (Z..M)"][1]) - 3 * ROWP) / 4)
    se = pts["seam end"]; r.extend([2 * se[1] / 4, 2 * (se[2] - scz) / 4])  # the seam ends at the scale (Y = 0 plane)
    r.append(2 * (pts["trim bottom"][1] - pts["body front bottom"][1]) / 5)  # the base front is vertical: 5 mm costs 2 px
    r.append(2 * (pts["trim bottom"][0] - pts["body front bottom"][0]) / 5)  # ... and directly below the body corner
    return np.array(r)

# Camera looking down and back at about 50 degrees, ~0.5 m away (the scale spans 820 px).
x0 = []
pos = np.array([0, -330., 420.]); tgt = np.array([0, 0, 60.])
fwd = (tgt - pos) / np.linalg.norm(tgt - pos); right = np.array([1., 0, 0]); up = np.cross(right, fwd)
Rm = np.stack([right, -up, fwd])  # camera axes: x right, y down, z forward
x0 += list(R.from_matrix(Rm).as_rotvec()) + list(-Rm @ pos)
x0.append(np.log(180.))
guess = {'rear seam': (260, 150, None), 'opening front': (230, 60, None), 'seam start': (270, 40, 150),
         'seam knee': (250, -20, 110), 'seam end': (220, -30, 100), 'cheek front top': (265, -40, 100),
         'body front bottom': (255, -200, 15), 'trim bottom': (255, -200, None)}
for n in names:
    X, Y, Z = guess[n]; x0 += [X, Y]
    if n not in TOP and n not in DESK: x0.append(np.log(Z))
x0 += [0, np.log(110)]
x0 += [0, -60, np.log(60), 0, -120, np.log(45)]
x0.append(0)
x0 = np.array(x0, float)
print("init rms", np.sqrt((residual(x0)[:-1]**2).mean()), residual(x0)[:8].round())
sol = least_squares(residual, x0, x_scale="jac")
rv, t, pts, (scx, scz), rows, f = unpack(sol.x)
res = residual(sol.x)[:2 * (2 * len(PAIRS) + 2 + 2 * len(ROWS))].reshape(-1, 2)
print(f'rms {np.sqrt((res ** 2).sum(1).mean()):.2f} px  max {np.abs(res).max():.1f} px  focal {f:.0f} px')
Rm = R.from_rotvec(rv).as_matrix(); cam = -Rm.T @ t; fwd = Rm[2]
print(f'camera at {np.round(cam).tolist()} mm, elevation {np.degrees(np.arcsin(-fwd[2])):.1f} deg, '
      f'roll {np.degrees(np.arctan2(Rm[0, 2], Rm[0, 0])):.1f}')
print(f"{'landmark':20s} {'half-width':>10s} {'Y':>7s} {'Z':>7s}   (mm; Y from the scale's plane)")
for n in names:
    X, Y, Z = pts[n]; print(f'{n:20s} {X:10.1f} {Y:7.1f} {Z:7.1f}')
print(f"{'scale':20s} {'cx '+format(scx,'.1f'):>10s} {0:7.1f} {scz:7.1f}")
for k, (cx, y, z) in rows.items(): print(f'{k:20s} {"cx "+format(cx,".1f"):>10s} {y:7.1f} {z:7.1f}')
# EXPORT=1 prints the solved camera as a spot/comparisons.json `exact` camera, in the model's
# frame (metres): the model puts the scale's face at y = -0.035 (fit Y = 0) and x = 0 at its middle.
if os.environ.get('EXPORT'):
    import json
    off = np.array([0, -35., 0])
    up = -Rm[1]
    out = {'position': [round(float(v), 5) for v in (cam + off) / 1000],
           'target': [round(float(v), 5) for v in (cam + off + 400 * fwd) / 1000],
           'up': [round(float(v), 5) for v in up], 'fov_vertical_deg': round(float(np.degrees(2 * np.arctan(H / 2 / f))), 4),
           'shift': [0.0, 0.0]}
    print(json.dumps({'exact': out}))
