# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Crop a spot-the-differences note: the photo, the recent model (the baseline
the note was written on) and the latest model, side by side around the circle,
with the circle drawn on each.

  uv run scripts/spot_feedback_crop.py spot/feedback/20261222/20261222-115245.txt

Writes work/feedback/<saved>.png. The circle is in the pixels of the photo the
app showed, spot/web/data/<model>/<photo>-photo.jpg; the renders beside it
(<photo>-before.jpg, <photo>-model.jpg) have the same size. Run scripts/spot_render.py <model> first if the GLB named in
the note is older than the one being compared.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent


def parse(text):
    saved = re.search(r'^saved: (\S+)', text, re.M).group(1)
    model, photo = re.search(r'^photo id: ([^/\s]+)/(\S+)', text, re.M).groups()
    x, y, r = (float(v) for v in re.search(r'^circle: x (\S+), y (\S+), radius (\S+)', text, re.M).groups())
    note = re.search(r'^note: (.*)$', text, re.M).group(1).strip()
    return saved, model, photo, x, y, r, note


def main():
    for arg in sys.argv[1:]:
        saved, model, photo, x, y, r, note = parse(Path(arg).read_text())
        data = ROOT/'spot/web/data'/model
        pad = max(r*1.6, 120)
        box = (int(max(x-pad, 0)), int(max(y-pad, 0)), int(x+pad), int(y+pad))
        tiles = []
        for kind in [k for k in ('photo', 'before', 'model') if (data/f'{photo}-{k}.jpg').is_file()]:
            im = Image.open(data/f'{photo}-{kind}.jpg').convert('RGB')
            ImageDraw.Draw(im).ellipse((x-r, y-r, x+r, y+r), outline=(255, 40, 40), width=3)
            tiles.append(im.crop((box[0], box[1], min(box[2], im.width), min(box[3], im.height))))
        out = Image.new('RGB', (tiles[0].width*len(tiles)+8*(len(tiles)-1), tiles[0].height), 'white')
        for i, tile in enumerate(tiles):
            out.paste(tile, (i*(tiles[0].width+8), 0))
        target = ROOT/'work/feedback'/f'{saved}.png'
        target.parent.mkdir(parents=True, exist_ok=True)
        out.save(target)
        print(f'{target.relative_to(ROOT)}  {model}/{photo}: {note}')


if __name__ == '__main__':
    main()
