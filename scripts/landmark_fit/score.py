# /// script
# dependencies = ["numpy"]
# ///
"""Acceptance score: project the model's landmarks through fixed cameras (no refit) and report pixel error.
  uv run scripts/landmark_fit/score.py cameras.json scripts/landmark_fit/<model>
cameras.json: {view: exact camera} as exported by solve.py EXPORT=..., or the 'exact' blocks in spot/comparisons.json.
"""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0]); sys.path.insert(0, sys.argv[2])
from cam import project
from points import MODEL
from obs import OBS
cams = json.load(open(sys.argv[1]))
for v, pts in OBS.items():
    c = cams[v]; names = list(pts)
    uv = project(np.array([MODEL[n] for n in names]), c['position'], c['target'], c['up'], c['fov_vertical_deg'], c['shift'])
    e = np.hypot(*(uv - np.array([pts[n] for n in names])).T)
    worst = sorted(zip(e, names), reverse=True)[:3]
    print(f"{v}: mean {e.mean():.1f} px, max {e.max():.1f} px; worst " + ", ".join(f"{n} {d:.0f}" for d, n in worst))
