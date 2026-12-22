#!/usr/bin/env python3
"""Copy the accepted clean 5100 build to docs/live/5100, the tracked copy other repos load.

Refuses unless the build came from the current commit with no uncommitted changes
to the files it is made from, so every published GLB names a reproducible source.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT/'work/ibm5100-clean/out'
LIVE = ROOT/'docs/live/5100'
SOURCES = ['scripts', 'models', 'textures']


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


dirty = git('status', '--porcelain', '--', *SOURCES)
if dirty:
    sys.exit('Commit the model sources first:\n'+dirty)
report = json.loads((BUILD/'report.json').read_text())
commit = git('rev-parse', 'HEAD')
if report.get('source_commit') != commit:
    sys.exit(f"Build came from {report.get('source_commit')}, HEAD is {commit}: run just render-clean first")
LIVE.mkdir(parents=True, exist_ok=True)
shutil.copyfile(BUILD/'ibm5100-clean.glb', LIVE/'ibm5100.glb')
(LIVE/'report.json').write_text(json.dumps(report, indent=2)+'\n')
size = (LIVE/'ibm5100.glb').stat().st_size
print(f'Published {LIVE/"ibm5100.glb"} ({size} bytes) from {commit[:12]}')
