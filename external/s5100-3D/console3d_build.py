#!/usr/bin/env python3
"""Build the vendored IBM 5100 GLB inside console-3D (not part of s5100-3D).

Runs the vendored scripts/ibm5100_clean_scene.py exactly as s5100-3D's
scripts/build_clean_5100.py does (same Blender flags, CPU, 48 samples), but
writes to console-3D's work/ibm5100-local/candidate-<time>/ and skips the
s5100-3D preview pages, which need ../lucy-3D. Nothing in s5100-3D is read or
written.

  uv run --no-project python -I scripts/gpu_slot.py uv run --no-project python -I external/s5100-3D/console3d_build.py
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
CONSOLE = HERE.parents[1]
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('--device', choices=['CPU', 'OPTIX'], default='CPU')
p.add_argument('--samples', type=int, default=48)
p.add_argument('--timeout', type=int, default=1800)
a = p.parse_args()
blender = shutil.which(os.environ.get('BLENDER_BIN', 'blender'))
if not blender:
    p.error('Blender not found; set BLENDER_BIN')
work = CONSOLE/'work/ibm5100-local'
candidate = work/('candidate-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
candidate.mkdir(parents=True)
env = os.environ.copy()
env['BLENDER_USER_RESOURCES'] = str(candidate/'blender-user')
cmd = [blender, '--background', '--factory-startup', '-noaudio', '--python-exit-code', '1',
       '--python', str(HERE/'scripts/ibm5100_clean_scene.py'), '--',
       '--out', str(candidate), '--device', a.device, '--samples', str(a.samples)]
print('Building vendored 5100; log:', candidate/'blender.log', flush=True)
with (candidate/'blender.log').open('w') as log:
    subprocess.run(cmd, cwd=HERE, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=a.timeout, check=True)
glb = candidate/'ibm5100-clean.glb'
report = json.loads((candidate/'report.json').read_text())
assert report['glb_round_trip'] == 'semantic names and bounds passed'
report['source'] = 'console-3D external/s5100-3D (see VENDORED.md)'
report['glb_bytes'] = glb.stat().st_size
report['glb_sha256'] = hashlib.sha256(glb.read_bytes()).hexdigest()
(candidate/'report.json').write_text(json.dumps(report, indent=2)+'\n')
print('Built', glb, report['glb_sha256'])
