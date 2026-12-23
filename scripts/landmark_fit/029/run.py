"""Run the shared solve.py for the IBM 029: part groups come
from the first word of each landmark name; 'cab' (cheeks and plinth) is the
fixed reference, every other group gets a fitted shift and scale.
  uv run --no-project --with numpy --with scipy --with opencv-python-headless python -I scripts/landmark_fit/029/run.py
  (EXPORT=cams.json KW=10000 as for solve.py; EXPORT_STAGE=cameras for the camera-only fit)"""
import pathlib, sys
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from points import MODEL
words = sorted({n.split()[0] for n in MODEL})
FIXED = {'cab'}
groups = {w: ('cab' if w in FIXED else w) for w in words}
solve = [w for w in words if w not in FIXED]
src = (here.parent / 'solve.py').read_text()
def sub(a, b):
    global src
    assert a in src, a
    src = src.replace(a, b)
sub("GROUPS = {'desk': 'desk', 'caster': 'desk', 'kb': 'kb', 'blue': 'blue', 'dsp': 'dsp', 'badge': 'badge', 'prn': 'prn'}", f"GROUPS = {groups!r}")
sub("group = lambda n: GROUPS.get(n.split()[0], 'desk')", "group = lambda n: GROUPS.get(n.split()[0], 'cab')")
sub("SOLVE = ['kb', 'blue', 'dsp', 'badge', 'prn']", f"SOLVE = {solve!r}")
sub("DESK_Z = os.environ.get('DESK_Z', '1') == '1'", "DESK_Z = False")
# Focal lengths from the photos' EXIF (Wikimedia Commons metadata), held fixed: the
# landmarks span too little depth to separate focal length from distance.
#   waelder: Canon PowerShot A430, f 5.4 mm, focal plane 2272 px / 0.188 in -> fx 2569 px
#            at 2272 wide, 1583 px at 1400 (vertical fov 36.7 deg)
#   lcm: Nikon D5000, f 32 mm on a 23.6 mm, 4288 px sensor -> fx 1898 px at 1400 (vfov 27.5 deg)
# FIXFOV=0 frees them.
FOCAL = {'waelder': 1583.0, 'lcm': 1898.0}
if __import__('os').environ.get('FIXFOV', '1') == '1':
    sub("    for i in range(len(views)): r.append(KW * x[i * NC + 7])  # k1 near zero unless needed",
        "    for i in range(len(views)): r.append(KW * x[i * NC + 7])  # k1 near zero unless needed\n"
        "    for i, v in enumerate(views): r.append(1e4 * (x[i * NC + 6] - np.log(%r[v] / cams0[v]['fp'])))" % FOCAL)
# EXPORT_STAGE=cameras exports the cameras of the camera-only fit (model as built) instead of the
# cameras that go with the part corrections.
if __import__('os').environ.get('EXPORT_STAGE') == 'cameras':
    sub("import pathlib; OUT =", "cams, parts = unpack(x1)\nimport pathlib; OUT =")
sys.argv = [str(here.parent / 'solve.py'), 'spot/web/data/029', str(here)]
NS = {'__name__': '__main__', '__file__': str(here.parent / 'solve.py')}
exec(compile(src, 'solve.py(029)', 'exec'), NS)
