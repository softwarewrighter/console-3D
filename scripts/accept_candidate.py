#!/usr/bin/env python3
"""Promote a visually reviewed candidate, with a concrete acceptance reason.

Normally from a reference comparison:  accept_candidate.py COMPARISON.json --reason ...
Where the reference GLB is not on this machine:
  accept_candidate.py --candidate work/<stem>/candidate-... --without-reference WHY --reason ...
which records that the reference comparison was skipped and still enforces the
model's budget when it has one.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('comparison',type=Path,nargs='?')
p.add_argument('--candidate',type=Path,help='candidate directory, with --without-reference')
p.add_argument('--without-reference',metavar='WHY',help='accept without a reference comparison, and why')
p.add_argument('--reason',required=True,help='Feature, evidence, measurement, and remaining mismatch after reviewing all views')
a=p.parse_args()
if bool(a.comparison)==bool(a.candidate) or bool(a.candidate)!=bool(a.without_reference):
    p.error('Give a comparison report, or --candidate with --without-reference.')
if a.comparison:
    report=a.comparison.resolve()
    r=json.loads(report.read_text())
    asset=Path(r['candidate']).resolve()
    if hashlib.sha256(asset.read_bytes()).hexdigest()!=r['candidate_sha256']:
        p.error('Candidate changed after comparison; compare it again.')
    if hashlib.sha256(Path(r.get('config_path',ROOT/'models/comparison.json')).read_bytes()).hexdigest()!=r['config_sha256']:
        p.error('Camera/alignment manifest changed after comparison; compare again.')
    candidate=asset.parent
else:
    candidate=a.candidate.resolve()
build=json.loads((candidate/'report.json').read_text())
model=build['model']
stem=model if model in ('trs80','pcdual','cor24','macbook') else 'ibm'+model
if candidate.parent != ROOT/'work'/stem or not candidate.name.startswith('candidate-'):
    p.error('Expected an unpromoted model candidate directory.')
assert build['glb_round_trip']=='mesh names and bounds passed'
for suffix in ('.glb','.blend','.obj','.mtl'):
    assert (candidate/(stem+suffix)).stat().st_size>0
glb_sha=hashlib.sha256((candidate/(stem+'.glb')).read_bytes()).hexdigest()
if a.comparison:
    budget=r['config']['budget'];stats=r['candidate_stats'];views=list(r['config']['views'])
    for view in views:
        assert (report.parent/('compare-'+view+'.png')).is_file()
else:
    config=ROOT/'models'/('comparison.json' if model=='1053' else 'comparison-'+model+'.json')
    budget=json.loads(config.read_text())['budget'] if config.is_file() else None
    stats={'triangles':build['triangle_count'],'mesh_nodes':build['mesh_count'],'glb_bytes':build['glb_bytes']}
    views=[]
if budget:
    for field in ('triangles','mesh_nodes','glb_bytes'):
        if stats[field]>budget[field]:p.error(f'{field} budget exceeded: {stats[field]} > {budget[field]}')
stamp=datetime.now().strftime('%Y%m%d-%H%M%S')
acceptance={'accepted_utc':datetime.now(timezone.utc).isoformat(),'comparison':str(report) if a.comparison else None,'candidate_sha256':glb_sha,'reason':a.reason,'budget':budget,'stats':stats,'reviewed_views':views}
if a.without_reference:
    acceptance['reference_comparison']='skipped: '+a.without_reference
(candidate/'acceptance.json').write_text(json.dumps(acceptance,indent=2)+'\n')
current=ROOT/'work'/stem/'out'
if current.exists():current.rename(current.with_name('out-before-accepted-'+stamp))
candidate.rename(current)
print('Accepted: '+str(current))
# The inspection preview needs Lucy's shared controls; report, don't fail, without them.
shared=Path(os.environ.get('LUCY_SHARED_ROOT',ROOT.parent/'lucy-3D/shared'))
if (shared/'viewer-controls.js').is_file():
    subprocess.run([sys.executable,str(ROOT/'scripts/make_preview.py')],check=True)
else:
    print('note: work/preview not rebuilt: Lucy shared controls not found at '+str(shared))
