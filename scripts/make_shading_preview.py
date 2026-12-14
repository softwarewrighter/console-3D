#!/usr/bin/env python3
"""Assemble the 2741 shading preview (baked AO and lighting).

Usage: make_shading_preview.py [BUILD_DIR] [--out DIR]
BUILD_DIR defaults to the accepted work/ibm2741/out; pass a candidate directory
to review one before acceptance. DIR defaults to work/shading-preview (served by
just shading-serve on port 5804); docs/live is the GitHub Pages copy.
"""
import argparse
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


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
    shutil.copyfile(ROOT/'web/shading.html', out/'index.html')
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
