"""Score the TRS-80 landmarks against fixed, exported cameras (solve.py EXPORT format), no refit.
  uv run --no-project --with numpy python -I scripts/landmark_fit/trs80/score.py cams.json [points_dir]
points_dir defaults to this directory (points.py); give another to score an older model's points."""
import importlib.util, json, pathlib, sys
import numpy as np
here = pathlib.Path(__file__).resolve().parent
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
obs = load(here / 'obs.py', 'obs'); pts = load(pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else here) / 'points.py', 'points')
cams = json.load(open(sys.argv[1]))
def proj(c, size, P):
    W, H = size; pos = np.array(c['position'], float); fwd = np.array(c['target'], float) - pos; fwd /= np.linalg.norm(fwd)
    up = np.array(c['up'], float); right = np.cross(fwd, up); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    fp = H / 2 / np.tan(np.radians(c['fov_vertical_deg']) / 2); m = max(W, H)
    c0 = (W / 2 - c['shift'][0] * m, H / 2 + c['shift'][1] * m)
    d = np.array(P, float) - pos; x, y, z = d @ right, d @ up, d @ fwd
    return np.array([c0[0] + fp * x / z, c0[1] - fp * y / z])
for v, uvs in obs.OBS.items():
    e = {n: float(np.hypot(*(proj(cams[v], obs.VIEWS[v]['size'], pts.MODEL[n]) - np.array(uv)))) for n, uv in uvs.items() if n in pts.MODEL}
    worst = max(e, key=e.get)
    print(f'{v:15s} mean {np.mean(list(e.values())):5.1f} px  max {e[worst]:5.1f} px ({worst})')
