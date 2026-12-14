#!/usr/bin/env python3
"""Assemble the 2741 shading preview (baked AO and lighting).

Usage: make_shading_preview.py [BUILD_DIR] [--out DIR]
BUILD_DIR defaults to the accepted work/ibm2741/out; pass a candidate directory
to review one before acceptance. DIR defaults to work/shading-preview (served by
just shading-serve on port 5804); docs/live is the GitHub Pages copy.
"""
import argparse
from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re
import shutil
import socket
import subprocess

ROOT = Path(__file__).resolve().parents[1]
GITHUB = 'https://github.com/softwarewrighter'


def head(repo):
    try:
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return ''


def footer(report):
    """The footer the X_eTaL repositories' live pages have: copyright, license,
    repository, the commits and tools the model was built with, and the build
    (host, this repository's commit, UTC time; data-sha for scripts that check
    which build is live)."""
    sep = '<span class="sep">&middot;</span>'
    sha = head(ROOT) or '0000000'
    extensions = (ROOT/'EXTENSIONS_COMMIT').read_text().strip()
    xetal_pin = ROOT/'X_eTaL-extensions/XETAL_COMMIT'
    xetal = xetal_pin.read_text().strip() if xetal_pin.is_file() else ''
    three = json.loads((ROOT/'web/vendor/three-provenance.json').read_text())['version']
    items = [f'<span>{html.escape((ROOT/"COPYRIGHT").read_text().strip())}</span>',
             f'<span><a href="{GITHUB}/console-3D/blob/main/LICENSE">MIT License</a></span>',
             f'<a href="{GITHUB}/console-3D">GitHub</a>']
    items += [f'<span>{name} <a href="{GITHUB}/{name}/commit/{c}">{c[:7]}</a></span>'
              for name, c in (('X_eTaL-extensions', extensions), ('X_eTaL', xetal)) if c]
    if report.get('blender'):
        items.append(f'<span>Blender {html.escape(report["blender"])}</span>')
    items += [f'<span>three.js {html.escape(three)}</span>',
              '<a href="2741/ibm2741.glb" download>Download the GLB</a>',
              '<a href="2741/report.json">Build report</a>']
    host = socket.gethostname().split('.')[0]
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M')
    items.append(f'<span class="build" data-sha="{sha[:7]}" title="Built on this host, from this commit, at this time">build({html.escape(host)} {sha[:7]} {stamp})</span>')
    return '<footer>\n  ' + f'{sep}\n  '.join(items) + '\n</footer>'


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('build', nargs='?', type=Path, default=ROOT/'work/ibm2741/out')
    p.add_argument('--out', type=Path, default=ROOT/'work/shading-preview')
    a = p.parse_args()
    build, out = a.build.resolve(), a.out.resolve()
    glb = build/'ibm2741.glb'
    if not glb.is_file():
        p.error(f'No ibm2741.glb in {build}; run: uv run scripts/build.py 2741 --candidate-only')
    report = json.loads((build/'report.json').read_text())
    if 'ambient_occlusion' not in report:
        print(f'note: {build} has no baked ambient occlusion')
    out.mkdir(parents=True, exist_ok=True)
    for name in ('shading.js', 'style.css'):
        shutil.copyfile(ROOT/'web'/name, out/name)
    page = (ROOT/'web/shading.html').read_text()
    page, count = re.subn(r'<footer>.*?</footer>', lambda _: footer(report), page, flags=re.S)
    assert count == 1, 'web/shading.html must have one <footer>'
    (out/'index.html').write_text(page)
    shutil.copytree(ROOT/'web/vendor', out/'vendor', dirs_exist_ok=True)
    (out/'2741').mkdir(exist_ok=True)
    shutil.copyfile(glb, out/'2741/ibm2741.glb')
    # Provenance for the published copy: what was built, when, and how.
    keep = ('model', 'generated_utc', 'blender', 'mesh_count', 'triangle_count', 'draw_calls', 'glb_bytes',
            'dimensions_m', 'glb_round_trip', 'dimension_status', 'ambient_occlusion')
    (out/'2741/report.json').write_text(json.dumps({k: report[k] for k in keep if k in report}, indent=2)+'\n')
    print(f'Shading preview: {build} -> {out}')
    print(f"  ambient occlusion: {report.get('ambient_occlusion', 'none')}")


if __name__ == '__main__':
    main()
