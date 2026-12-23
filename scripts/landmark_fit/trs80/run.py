"""Run the shared solve.py for the TRS-80 keyboard and expansion interface: part groups come
from the first word of each landmark name; 'case' and 'end' (the keyboard case outline) are the
fixed reference, every other group gets a fitted shift and scale.
  uv run --no-project --with numpy --with scipy --with opencv-python-headless python -I scripts/landmark_fit/trs80/run.py
  (EXPORT=cams.json KW=10000 as for solve.py; EXPORT_STAGE=cameras for the camera-only fit)"""
import pathlib, sys
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from points import MODEL
words = sorted({n.split()[0] for n in MODEL})
FIXED = {'case', 'end'}
groups = {w: ('case' if w in FIXED else w) for w in words}
solve = [w for w in words if w not in FIXED]
src = (here.parent / 'solve.py').read_text()
def sub(a, b):
    global src
    assert a in src, a
    src = src.replace(a, b)
sub("GROUPS = {'desk': 'desk', 'caster': 'desk', 'kb': 'kb', 'blue': 'blue', 'dsp': 'dsp', 'badge': 'badge', 'prn': 'prn'}", f"GROUPS = {groups!r}")
sub("group = lambda n: GROUPS.get(n.split()[0], 'desk')", "group = lambda n: GROUPS.get(n.split()[0], 'case')")
sub("SOLVE = ['kb', 'blue', 'dsp', 'badge', 'prn']", f"SOLVE = {solve!r}")
sub("DESK_Z = os.environ.get('DESK_Z', '1') == '1'", "DESK_Z = False")
# EXPORT_STAGE=cameras exports the cameras of the camera-only fit (model as built) instead of the
# cameras that go with the part corrections.
if __import__('os').environ.get('EXPORT_STAGE') == 'cameras':
    sub("import pathlib; OUT =", "cams, parts = unpack(x1)\nimport pathlib; OUT =")
sys.argv = [str(here.parent / 'solve.py'), 'spot/web/data/trs80', str(here)]
NS = {'__name__': '__main__', '__file__': str(here.parent / 'solve.py')}
exec(compile(src, 'solve.py(trs80)', 'exec'), NS)
