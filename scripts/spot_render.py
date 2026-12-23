#!/usr/bin/env python3
# /// script
# dependencies = ["pillow>=11"]
# ///
"""Render the spot-the-differences comparisons and write the app's data.

Usage: spot_render.py [--device METAL|OPTIX|CUDA|CPU] [--samples N] [--candidates] [--public] [ONLY ...]
ONLY is a model id (029) or model/comparison (029/lcm); without it every
comparison is rendered. Reads spot/comparisons.json and each model's accepted
work/<stem>/out/<stem>.glb, or with --candidates its newest candidate where
that is newer, to review a revision before accepting it. Writes, under spot/web/data/:
  <model>/<comparison>-photo.jpg   the photo, longest side at most 1400 px
  <model>/<comparison>-model.jpg   our model from the matched camera, same size
                                   (the viewer's placeholder while the GLB loads)
  <model>/<comparison>-before.jpg  the baseline model (the revision the last round
                                   of feedback was given on) from the same camera
  <model>/<stem>.glb               the accepted model, for the interactive viewer
  <model>/prior-<stem>.glb         the baseline model, interactive beside it
  manifest.json                    the app's list, in comparisons.json order, with
                                   each matched camera in glTF coordinates (Y up)
A comparison names its photo either by `source`, a slug in the licensed photo
catalog references/licensed/photos.json (author, license, file page and changes
come from there and are shown in the app), or by a `photo` path and a free-text
`credit` (rights not established: local review only). `crop` [left, top, right,
bottom] as fractions of the photo keeps one machine of a larger scene; `hide`
lists model parts the photo does not show. A model with `glb` uses that file
(spot/external/: a sibling repository's model, provenance in the .json beside it)
instead of work/<stem>/out/. A top-level `baseline` folder holds <model>.glb
for each model as the tester saw it: the app shows photo | recent | latest.
--public leaves out every comparison
whose photo has no established license, for a published build.

and, for matching the camera, work/spot/<model>-<comparison>-check.jpg: the
photo, the render, and the two blended.

Then scripts/spot_bob.py renders each view again with Bob (<comparison>-bob.jpg,
cached, so unchanged views are skipped) and the manifest lists the Bob render of
every view whose GLB and camera it still matches. SPOT_BOB=0 leaves Bob out; a
Bob failure is reported and does not stop the run.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'spot/web/data'
CHECK = ROOT/'work/spot'
LONGEST = 1400
BACKGROUND = (201, 205, 208)


CATALOG = {e['slug']: e for e in json.loads((ROOT/'references/licensed/photos.json').read_text())['photos']}


def source(c):
    """The photo path and its attribution (None when no license is established)."""
    if 'source' not in c:
        return ROOT/c['photo'], None
    e = CATALOG[c['source']]
    changes = [e['changes']]
    if 'crop' in c:
        changes.append('cropped to the {}'.format(c.get('crop_subject', 'machine compared')))
    changes.append(f'scaled to at most {LONGEST} px for display')
    return ROOT/e['local'], {
        'title': e['commons_file'], 'author': e['author'], 'license': e['license'], 'license_url': e['license_url'],
        'file_page': e['file_page'], 'changes': '; '.join(changes), 'via': e.get('via', 'Wikimedia Commons'),
        'share_alike': '-SA' in e['license'].replace(' ', '-')}


def crop_box(c, size):
    l, t, r, b = c.get('crop', [0, 0, 1, 1])
    return round(l*size[0]), round(t*size[1]), round(r*size[0]), round(b*size[1])


def open_photo(c):
    path, _ = source(c)
    im = Image.open(path).convert('RGB')
    return im.crop(crop_box(c, im.size)) if 'crop' in c else im


def camera(c):
    if 'camera' in c:
        return c['camera']
    path, view_id = c['camera_from'].split('#')
    view = next(v for v in json.loads((ROOT/path).read_text())['views'] if v['id'] == view_id)
    out = {'location': view['camera_location'], 'lens': view['lens_mm']}
    if 'camera_rotation_matrix' in view:
        out['rotation_matrix'] = view['camera_rotation_matrix']
    else:
        out['target'] = view['camera_target']
    return out


def model_glb(model, candidates):
    if 'glb' in model:  # a sibling repository's model, copied with its provenance
        return ROOT/model['glb']
    out = ROOT/'work'/model['stem']/'out'/(model['stem']+'.glb')
    if candidates:
        built = sorted((ROOT/'work'/model['stem']).glob(f"candidate-*/{model['stem']}.glb"))
        if built and (not out.is_file() or built[-1].stat().st_mtime > out.stat().st_mtime):
            return built[-1]
    return out


def blender(glb, png, job):
    run = subprocess.run(['blender', '--background', '--factory-startup', '-noaudio', '--python-exit-code', '1',
                          '--python', str(ROOT/'scripts/spot_render_blender.py'), '--', str(glb), str(png), str(job)],
                         capture_output=True, text=True)
    if run.returncode or not Path(png).is_file():
        raise SystemExit(f"{glb.name}: Blender failed\n{run.stdout[-2000:]}\n{run.stderr[-2000:]}")
    return Image.open(png).convert('RGBA')


def flatten(rgba, size):
    flat = Image.new('RGB', size, BACKGROUND)
    flat.paste(rgba, mask=rgba.split()[3])
    return flat


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(model, c, device, samples, glb, before):
    photo = open_photo(c)
    scale = min(1, LONGEST/max(photo.size))
    size = (round(photo.width*scale), round(photo.height*scale))
    photo = photo.resize(size, Image.LANCZOS) if scale < 1 else photo
    target = DATA/model['id']
    target.mkdir(parents=True, exist_ok=True)
    photo.save(target/f"{c['id']}-photo.jpg", quality=90)
    with tempfile.TemporaryDirectory() as tmp:
        job = Path(tmp)/'job.json'
        job.write_text(json.dumps({'width': size[0], 'height': size[1], 'camera': camera(c), 'device': device, 'samples': samples,
                                    'hide': c.get('hide', []), 'frame': c.get('frame', [])}))
        png = Path(tmp)/'render.png'
        rgba = blender(glb, png, job)
        cam = Path(str(png)+'.camera.json').read_text()
        (target/f"{c['id']}-camera.json").write_text(cam)
        flat = flatten(rgba, size)
        flat.save(target/f"{c['id']}-model.jpg", quality=90)
        if before and sha(before) == sha(glb):
            flat.save(target/f"{c['id']}-before.jpg", quality=90)
        elif before:  # the same camera, so the two revisions line up
            job2 = Path(tmp)/'before.json'
            job2.write_text(json.dumps({'width': size[0], 'height': size[1], 'camera': {'exact': json.loads(cam)}, 'device': device,
                                        'samples': samples, 'hide': c.get('hide', []), 'lenient': True}))
            flatten(blender(before, Path(tmp)/'before.png', job2), size).save(target/f"{c['id']}-before.jpg", quality=90)
    CHECK.mkdir(parents=True, exist_ok=True)
    sheet = Image.new('RGB', (size[0]*3, size[1]), 'white')
    sheet.paste(photo, (0, 0)); sheet.paste(flat, (size[0], 0)); sheet.paste(Image.blend(photo, flat, .5), (size[0]*2, 0))
    sheet.thumbnail((2400, 900))
    sheet.save(CHECK/f"{model['id']}-{c['id']}-check.jpg", quality=85)
    print(f"  {model['id']}/{c['id']}: {size[0]}x{size[1]}")


def attribution_text(a):
    return f"\u201c{a['title']}\u201d by {a['author']}, {a['license']}, via {a['via']}. Changes: {a['changes']}."


def gltf(v):
    """Blender (Z up, front -Y) to glTF (Y up, front +Z)."""
    return [v[0], v[2], -v[1]]


def view(path, hide):
    cam = json.loads(path.read_text())
    return {'position': gltf(cam['position']), 'target': gltf(cam['target']), 'up': gltf(cam['up']),
            'fov': cam['fov_vertical_deg'], 'shift': cam['shift'], 'hide': hide}


def bob_renders(manifest):
    """Bob renders of every listed view (scripts/spot_bob.py, which skips the unchanged ones)."""
    if os.environ.get('SPOT_BOB', '1') == '0' or not manifest['models']:
        return
    with tempfile.TemporaryDirectory() as tmp:
        listed = Path(tmp)/'manifest.json'
        listed.write_text(json.dumps(manifest))
        try:
            run = subprocess.run(['uv', 'run', '--quiet', str(ROOT/'scripts/spot_bob.py'), '--no-manifest', '--manifest', str(listed)],
                                 timeout=1800)
            if run.returncode:
                print(f'  Bob renders: exit {run.returncode} (continuing without the failed ones)')
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f'  Bob renders skipped: {e}')


def bob_fields(model, c):
    """The view's Bob render (scripts/spot_bob.py) if it is of this GLB and camera, else nothing."""
    folder = DATA/model['id']
    side, jpg, cam = folder/f"{c['id']}-bob.json", folder/f"{c['id']}-bob.jpg", folder/f"{c['id']}-camera.json"
    if not (side.is_file() and jpg.is_file() and cam.is_file()):
        return {}
    s = json.loads(side.read_text())
    if s.get('glb_sha256') != model['glb_sha256'] or s.get('camera_sha256') != sha(cam)[:12] \
            or s.get('size') != [c['width'], c['height']] or not s.get('aligned', True):
        return {}
    return {'bob': f"data/{model['id']}/{c['id']}-bob.jpg", 'bob_ms': s['ms']}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--device', default='METAL')
    p.add_argument('--samples', type=int, default=96)
    p.add_argument('--candidates', action='store_true')
    p.add_argument('--public', action='store_true')
    p.add_argument('only', nargs='*')
    a = p.parse_args()
    spec = json.loads((ROOT/'spot/comparisons.json').read_text())
    baseline = ROOT/spec['baseline'] if 'baseline' in spec else None
    manifest = {'generated_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'models': []}
    for model in spec['models']:
        glb = model_glb(model, a.candidates)
        before = baseline/f"{model['id']}.glb" if baseline and (baseline/f"{model['id']}.glb").is_file() else None
        if not glb.is_file():
            print(f"  skip {model['id']}: no {glb.relative_to(ROOT)}")
            continue
        report = json.loads((glb.with_suffix('.json') if 'glb' in model else glb.parent/'report.json').read_text())
        (DATA/model['id']).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(glb, DATA/model['id']/glb.name)
        if glb.parent.name.startswith('candidate-'):
            print(f"  {model['id']}: candidate {glb.parent.name}")
        if before:  # the prior revision, interactive beside the latest
            shutil.copyfile(before, DATA/model['id']/f'prior-{glb.name}')
        entry = {'id': model['id'], 'name': model['name'], 'glb': f"data/{model['id']}/{glb.name}",
                 'before_glb': f"data/{model['id']}/prior-{glb.name}" if before else None,
                 'glb_sha256': hashlib.sha256(glb.read_bytes()).hexdigest()[:12],
                 'glb_generated_utc': report.get('generated_utc', ''),
                 'before_sha256': sha(before)[:12] if before else None,
                 'before_generated_utc': json.loads(before.with_suffix('.json').read_text()).get('glb_generated_utc')
                                         if before and before.with_suffix('.json').is_file() else None,
                 'baseline': baseline.name if before else None, 'comparisons': []}
        for c in model['comparisons']:
            path, attribution = source(c)
            if a.public and not attribution:
                continue
            wanted = not a.only or model['id'] in a.only or f"{model['id']}/{c['id']}" in a.only
            files = [DATA/model['id']/f"{c['id']}-{k}" for k in ('photo.jpg', 'model.jpg', 'camera.json')+(('before.jpg',) if before else ())]
            if wanted or not all(f.is_file() for f in files):
                render(model, c, a.device, a.samples, glb, before)
            w, h = Image.open(files[0]).size
            x0, y0, x1, y1 = crop_box(c, Image.open(path).size)
            entry['comparisons'].append({'id': c['id'], 'photo': f"data/{model['id']}/{c['id']}-photo.jpg",
                                         'model': f"data/{model['id']}/{c['id']}-model.jpg",
                                         'before': f"data/{model['id']}/{c['id']}-before.jpg" if before else None, 'width': w, 'height': h,
                                         'source_photo': str(path.relative_to(ROOT)), 'source_size': [x1-x0, y1-y0], 'source_offset': [x0, y0],
                                         'photo_sha256': hashlib.sha256(files[0].read_bytes()).hexdigest()[:12],
                                         'source_slug': c.get('source', ''),
                                         'credit': attribution_text(attribution) if attribution else c['credit'],
                                         'attribution': attribution, 'view': view(files[2], c.get('hide', []))})
        if not entry['comparisons']:
            continue
        manifest['models'].append(entry)
    bob_renders(manifest)
    # Several agents may render at once: the manifest write and the prune
    # below run one at a time, and each run re-reads every model's files.
    import fcntl
    CHECK.mkdir(parents=True, exist_ok=True)
    lock = open(CHECK/'manifest.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    for m in manifest['models']:
        for c in m['comparisons']:
            c.update(bob_fields(m, c))
    (DATA/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    # Keep data/ to what the manifest uses: trunk copies the whole folder, so a
    # left-over photo from a dropped comparison would otherwise be published.
    used = {'manifest.json'}
    for m in manifest['models']:
        used.add(m['glb'][len('data/'):])
        if m['before_glb']:
            used.add(m['before_glb'][len('data/'):])
        for c in m['comparisons']:
            for f in (c['photo'], c['model'], c['before']):
                if f:
                    used.add(f[len('data/'):])
            used.add(c['photo'][len('data/'):].replace('-photo.jpg', '-camera.json'))
            if c.get('bob'):
                used.add(c['bob'][len('data/'):])
                used.add(c['bob'][len('data/'):].replace('-bob.jpg', '-bob.json'))
    for f in sorted(DATA.rglob('*')):
        if f.is_file() and str(f.relative_to(DATA)) not in used:
            f.unlink()
            print(f'  removed unused data/{f.relative_to(DATA)}')
    for folder in sorted(DATA.iterdir()):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    # One rebuild (and one page reload) of a running `just spot-serve`, which
    # watches the app's sources and rebuild.stamp but not data/.
    # Real content, not a touch: the watcher has missed bare mtime changes.
    (ROOT/'spot/web/rebuild.stamp').write_text(manifest['generated_utc']+'\n')
    print(f"Manifest: {sum(len(m['comparisons']) for m in manifest['models'])} comparisons -> {(DATA/'manifest.json').relative_to(ROOT)}")


if __name__ == '__main__':
    main()
