#!/usr/bin/env python3
# /// script
# dependencies = ["pillow>=11"]
# ///
"""Build the licensed reference photo catalog, references/licensed/photos.json.

Candidates come from the Vintage Computer Photo Index (a printed copy is kept as
references/licensed/vintage-computer-photo-index-2026-12-20.pdf). The index is
only a finding aid: every license, author and size recorded here is read from
the Wikimedia Commons file page itself through the Commons API, and every
downloaded original is checked against the SHA-1 that Commons publishes.

Photos marked with a model are downloaded to work/licensed-originals/ (not in
git) and kept in the repository as references/licensed/<slug>.jpg, resized to
at most 2400 px on the longest side; that change is recorded for attribution.
Photos without a model yet are cataloged, not downloaded.

The CC legal code each license names is kept in references/licensed/licenses/.

Usage: licensed_photos.py [--offline]   (--offline reuses the recorded metadata)
"""
import argparse
import html
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'references/licensed'
ORIGINALS = ROOT/'work/licensed-originals'
INDEX = 'references/licensed/vintage-computer-photo-index-2026-12-20.pdf'
LONGEST = 2400
AGENT = {'User-Agent': 'console-3D-provenance-check/1.0'}

# slug, machine, Commons file name, our model (None: no model yet)
PHOTOS = [
    ('2741-nierstrasz', 'IBM 2741 communications terminal', 'IBM 2741 Communications Terminal.jpg', '2741'),
    ('pc5150-rijcke', 'IBM PC 5150', 'Ibm pc 5150.jpg', 'pcdual'),
    ('pc5150-boffy', 'IBM PC 5150', 'IBM PC 5150.jpg', 'pcdual'),
    ('5151-steverenouk', 'IBM 5151 monochrome monitor', '5151 monochrome monitor.jpg', None),
    ('5153-xt-ethan-long', 'IBM 5153 color monitor', 'IBM Personal Computer XT with 5153 Color Monitor (53998049768).jpg', None),
    ('5151-5153-5154-lgr', 'IBM 5151, 5153, 5154 monitors', 'IBM 5151, 5153, 5154 monitors.jpg', None),
    ('029-mabel', 'IBM 029 card punch', 'LCM - IBM 029 Card Punch 01.jpg', '029'),
    ('029-waelder', 'IBM 029 card punch', 'IBM card punch 029.JPG', '029'),
    ('5100-mfk-bern', 'IBM 5100', 'IBM 5100 - MfK Bern.jpg', '5100'),
    ('5100-norsk-teknisk', 'IBM 5100', 'IBM 5100 (photo from Norsk Teknisk Museum collection) (1).jpg', '5100'),
    ('5110-ridai', 'IBM 5110', 'IBM 5110 computer - Ridai Museum of Modern Science, Tokyo - DSC07664.JPG', None),
    ('5120-grossi-1', 'IBM 5120', 'IBM 5120 foto1.jpg', None),
    ('5120-grossi-4', 'IBM 5120', 'IBM 5120 foto4.jpg', None),
    ('1130-chm-2022', 'IBM 1130 (with 1053 console printer)', 'IBM 1130 at CHM 2022.agr.jpg', '1130 and 1053'),
    ('1130-chm', 'IBM 1130 (with 1053 console printer)', 'IBM 1130 at CHM.agr.JPG', '1130 and 1053'),
    ('3279-s3g-finnegan', 'IBM 3279-S3G', 'IBM 3279-S3G.jpg', '3279'),
    ('3279-rcsri', 'IBM 3279 (subtype unconfirmed)', 'IBM-3279.jpg', '3279'),
    ('trs80-binarysequence', 'TRS-80 Model I', 'Radio Shack Tandy TRS-80 Model I.JPG', 'trs80'),
    # Commons refused this original to scripts (HTTP 429); it was downloaded in
    # a browser and matched against the Commons SHA-1 before use.
    ('trs80-flominator', 'TRS-80 Model I', 'TRS-80 Model I - Rechnermuseum HFU 2192.jpg', 'trs80'),
    # The later Model I with the numeric keypad and 5.25-inch drives (the one modelled, 2026-12-22).
    ('trs80-jueden', 'TRS-80 Model I with keypad and drives', 'TRS-80 Model 1 - Setup with drives.png', 'trs80'),
    ('trs80-davejones', 'TRS-80 Model I with keypad', 'Radio Shack Tandy TRS-80 Model I System.JPG', 'trs80'),
    ('trs80-rama', 'TRS-80 Model I keyboard and expansion interface', 'Radioshack TRS80-IMG 7206.jpg', 'trs80'),
]
# The index's archive holds "Radio_Shack_Tandy_TRS-80_Model_I_System.JPG" only as
# a resized copy from esocop.org whose bytes match no Commons file; that copy is
# not used. trs80-davejones above is the Commons original, checked by SHA-1.
# Princeton HX-12E/HX-9E: the index found no openly licensed photo (BYTE ad only).
# Photos that are the repository owner's own work, under the repository's
# MIT license (LICENSE): not on Commons, shown unmodified.
REPO = 'https://github.com/softwarewrighter/console-3D/blob/main/'
OWN = [
    {'slug': 'cor24-wright', 'machine': 'COR24-TB board', 'model': 'cor24', 'local': 'references/cor24-photo.jpg',
     'author': 'Michael A. Wright', 'license': 'MIT', 'license_url': REPO+'LICENSE',
     'file_page': REPO+'references/cor24-photo.jpg', 'commons_file': 'cor24-photo.jpg', 'via': 'the console-3D repository',
     'changes': 'Unmodified'},
]
# Where the Commons metadata has no artist field, the author named on the file page.
AUTHORS = {'IBM PC 5150.jpg': 'Boffy b'}  # "I, Boffy b took this photo of my IBM PC"


# Photos found by searching Wikimedia Commons rather than through the index.
FOUND_VIA = {name: 'Wikimedia Commons search, 2026-12-22' for name in
             ('TRS-80 Model 1 - Setup with drives.png', 'Radio Shack Tandy TRS-80 Model I System.JPG')}
FOUND_VIA['Radioshack TRS80-IMG 7206.jpg'] = 'Suggested by the repository owner, 2026-12-23'


def text(markup):
    return html.unescape(re.sub(r'\s*\(talk\)', '', re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', markup or ''))).strip())


def commons(names):
    q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'prop': 'imageinfo',
                                'iiprop': 'url|size|sha1|extmetadata', 'titles': '|'.join('File:'+n for n in names)})
    data = json.load(urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php?'+q, headers=AGENT)))
    found = {}
    for page in data['query']['pages'].values():
        info = page['imageinfo'][0]; m = info['extmetadata']
        get = lambda k: m.get(k, {}).get('value', '')
        found[page['title'][5:]] = {
            'file_page': info['descriptionurl'], 'original_url': info['url'],
            'original_size': [info['width'], info['height']], 'original_sha1': info['sha1'],
            'author': text(get('Artist')) or text(get('Credit')), 'license': get('LicenseShortName'),
            'license_url': get('LicenseUrl'), 'attribution_required': get('AttributionRequired') == 'true'}
    return found


def fetch(url, dst, sha1):
    for attempt in range(6):
        if dst.is_file() and hashlib.sha1(dst.read_bytes()).hexdigest() == sha1:
            return
        try:
            dst.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers=AGENT)).read())
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
        time.sleep(8*(attempt+1))
    raise SystemExit(f'{dst.name}: SHA-1 does not match Commons after retries')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--offline', action='store_true')
    a = p.parse_args()
    catalog_path = OUT/'photos.json'
    old = {e['slug']: e for e in json.loads(catalog_path.read_text())['photos']} if catalog_path.is_file() else {}
    meta = {} if a.offline else commons([name for _, _, name, _ in PHOTOS])
    ORIGINALS.mkdir(parents=True, exist_ok=True)
    entries = []
    for slug, machine, name, model in PHOTOS:
        entry = {'slug': slug, 'machine': machine, 'model': model or 'no model yet', 'commons_file': name}
        entry.update(old.get(slug, {}) if a.offline else meta[name])
        entry['author'] = entry.get('author') or AUTHORS.get(name, '')
        entry['found_via'] = FOUND_VIA.get(name, INDEX if name != 'IBM 2741 Communications Terminal.jpg' else 'references/README.md')
        entry['via'] = 'Wikimedia Commons'
        if not a.offline:
            entry['metadata_checked'] = date.today().isoformat()
        if model:
            ext = name.rsplit('.', 1)[1].lower()
            original = ORIGINALS/f'{slug}.{ext}'  # distinct names: the Mac file system ignores case
            fetch(entry['original_url'], original, entry['original_sha1'])
            im = Image.open(original).convert('RGB')
            scale = min(1, LONGEST/max(im.size))
            if scale < 1:
                im = im.resize((round(im.width*scale), round(im.height*scale)), Image.LANCZOS)
            local = OUT/f'{slug}.jpg'
            im.save(local, quality=90)
            entry['local'] = str(local.relative_to(ROOT))
            entry['local_size'] = list(im.size)
            entry['changes'] = (f'Resized from {entry["original_size"][0]}x{entry["original_size"][1]} to '
                                f'{im.width}x{im.height}' if scale < 1 else 'Re-encoded as JPEG, not resized')
        entries.append(entry)
        print(f"{slug:24} {entry['license']:14} {entry['author'][:40]}")
    for own in OWN:
        im = Image.open(ROOT/own['local'])
        entries.append(dict(own, local_size=list(im.size)))
        print(f"{own['slug']:24} {own['license']:14} {own['author']}")
    catalog = {'about': 'Openly licensed reference photos. License, author and SHA-1 come from each Commons file page; '
                        'the photo index PDF is only the finding aid. Credit the author, link the file page and license, '
                        'and state the changes when showing a photo.',
               'photos': entries}
    catalog_path.write_text(json.dumps(catalog, indent=1)+'\n')
    print(f'{len(entries)} photos -> {catalog_path.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
