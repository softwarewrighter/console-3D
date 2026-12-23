# /// script
# dependencies = ["numpy", "scipy", "opencv-python-headless"]
# ///
"""Per-landmark 3D moves (mm) from the last solve, and photo overlays: green measured, red current, cyan corrected.
  uv run scripts/landmark_fit/deltas.py spot/web/data/<model> scripts/landmark_fit/<model> <out dir>
"""
import sys, runpy, numpy as np, cv2
here = sys.argv[0].rsplit('/', 1)[0]; data, mdir, out = sys.argv[1:4]
sys.argv = [here + '/solve.py', data, mdir]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(here + '/solve.py', run_name='solve')
import pathlib
x = np.load(pathlib.Path('work/landmark_fit') / pathlib.Path(mdir).name / 'solution.npy'); cams, parts = g['unpack'](x)
seen = sorted({n for v in g['OBS'] for n in g['OBS'][v]})
print('point            moves (mm)   x     y     z    seen in')
for n in seen:
    d = (g['world'](n, parts) - np.array(g['MODEL'][n])) * 1000
    print(f"  {n:14s}        {d[0]:+5.0f} {d[1]:+5.0f} {d[2]:+5.0f}    {sum(n in g['OBS'][v] for v in g['OBS'])}")
for v in g['OBS']:
    im = cv2.imread(f'{data}/{v}-photo.jpg')
    c0 = g['cams0'][v]; base = (c0['Rm'], c0['pos'], c0['fp'], 0.0, c0['c0'])
    # current model through the refitted camera (red), corrected model (cyan), measured (green)
    for n, uv in g['OBS'][v].items():
        a = g['proj'](cams[v], np.array(g['MODEL'][n], float)); b = g['proj'](cams[v], g['world'](n, parts))
        cv2.line(im, tuple(map(int, a)), tuple(map(int, uv)), (0, 0, 255), 2)
        cv2.circle(im, tuple(map(int, a)), 5, (0, 0, 255), -1)
        cv2.circle(im, tuple(map(int, uv)), 7, (0, 255, 0), 2)
        cv2.drawMarker(im, tuple(map(int, b)), (255, 255, 0), cv2.MARKER_CROSS, 12, 2)
        cv2.putText(im, n, (int(uv[0]) + 8, int(uv[1]) - 6), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 255, 0), 1, cv2.LINE_AA)
    cv2.imwrite(f'{out}/fit-{v}.jpg', im)
