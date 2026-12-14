#!/usr/bin/env python3
"""Assemble the live 3D shading preview (baked AO and lighting) for every built model.

Usage: make_shading_preview.py [--candidates] [--out DIR]
Each model comes from its accepted work/<stem>/out. With --candidates, the
newest candidate with a report is used where it is newer, to review builds
before acceptance. DIR defaults to work/shading-preview (served by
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
# id, stem, name; the page lists them in this order.
MODELS = [
    ('2741', 'ibm2741', 'IBM 2741 APL terminal'),
    ('1053', 'ibm1053', 'IBM 1053 console printer'),
    ('5471', 'ibm5471', 'IBM 5471 printer-keyboard'),
    ('3279', 'ibm3279', 'IBM 3279 graphics terminal'),
    ('029', 'ibm029', 'IBM 029 keypunch'),
    ('pcdual', 'pcdual', 'IBM PC, two monitors'),
    ('trs80', 'trs80', 'TRS-80 Model I'),
    ('cor24', 'cor24', 'COR24-TB board'),
    ('macbook', 'macbook', 'MacBook Pro M1 Max'),
]
REPORT_KEYS = ('model', 'generated_utc', 'blender', 'mesh_count', 'triangle_count', 'draw_calls', 'glb_bytes',
               'dimensions_m', 'glb_round_trip', 'dimension_status', 'ambient_occlusion')


def head(repo):
    try:
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return ''


def footer(blender):
    """The footer the X_eTaL repositories' live pages have: copyright, license,
    repository, the commits and tools the models were built with, and the build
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
    if blender:
        items.append(f'<span>Blender {html.escape(", ".join(sorted(blender)))}</span>')
    items += [f'<span>three.js {html.escape(three)}</span>', '<a href="models.json">Models</a>']
    host = socket.gethostname().split('.')[0]
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M')
    items.append(f'<span class="build" data-sha="{sha[:7]}" title="Built on this host, from this commit, at this time">build({html.escape(host)} {sha[:7]} {stamp})</span>')
    return '<footer>\n  ' + f'{sep}\n  '.join(items) + '\n</footer>'


def source(stem, candidates):
    out = ROOT/'work'/stem/'out'
    if candidates:
        built = sorted((ROOT/'work'/stem).glob('candidate-*/report.json'))
        if built and (not (out/'report.json').is_file() or built[-1].stat().st_mtime > (out/'report.json').stat().st_mtime):
            return built[-1].parent
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--candidates', action='store_true')
    p.add_argument('--out', type=Path, default=ROOT/'work/shading-preview')
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    manifest, blender = [], set()
    for model, stem, name in MODELS:
        build = source(stem, a.candidates)
        glb = build/(stem+'.glb')
        if not glb.is_file():
            print(f'  skip {model}: no {glb.relative_to(ROOT)}')
            continue
        report = json.loads((build/'report.json').read_text())
        blender.add(report.get('blender', ''))
        (out/model).mkdir(exist_ok=True)
        shutil.copyfile(glb, out/model/(stem+'.glb'))
        (out/model/'report.json').write_text(json.dumps({k: report[k] for k in REPORT_KEYS if k in report}, indent=2)+'\n')
        manifest.append({'id': model, 'name': name, 'glb': f'{model}/{stem}.glb', 'report': f'{model}/report.json',
                         'bytes': glb.stat().st_size, 'ambient_occlusion': 'ambient_occlusion' in report})
        ao = report.get('ambient_occlusion')
        print(f"  {model}: {build.relative_to(ROOT)}, {glb.stat().st_size} bytes, AO {ao['size_px'] if ao else 'none'}")
    # Drop model folders (and only those) for models no longer published.
    for stale in {d for d in out.iterdir() if d.is_dir() and (d/'report.json').is_file()} - {out/m['id'] for m in manifest}:
        shutil.rmtree(stale)
    (out/'models.json').write_text(json.dumps(manifest, indent=2)+'\n')
    for name in ('shading.js', 'style.css'):
        shutil.copyfile(ROOT/'web'/name, out/name)
    page = (ROOT/'web/shading.html').read_text()
    page, count = re.subn(r'<footer>.*?</footer>', lambda _: footer(blender - {''}), page, flags=re.S)
    assert count == 1, 'web/shading.html must have one <footer>'
    (out/'index.html').write_text(page)
    shutil.copytree(ROOT/'web/vendor', out/'vendor', dirs_exist_ok=True)
    print(f'Shading preview: {len(manifest)} models -> {out}')


if __name__ == '__main__':
    main()
