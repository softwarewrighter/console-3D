# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11"]
# ///
"""The 2741's printed APL key legends, textures/2741-apl-keyboard.png.

An 8 x 8 atlas, one cell per key of models/2741-keyboard.json in order (the
model maps each keycap to its cell). APL symbol over a large italic letter, as on
the real caps. Uses GNU FreeFont where installed (Linux), else STIX (macOS).
Called by make_decals.py; uv run this file to redo only these legends.
"""
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = {
    'symbol': ['/usr/share/fonts/gnu-free/FreeSans.otf', '/System/Library/Fonts/Supplemental/STIXGeneral.otf'],
    'italic': ['/usr/share/fonts/gnu-free/FreeSerifItalic.otf', '/System/Library/Fonts/Supplemental/STIXGeneralItalic.otf'],
}


# For glyphs the first font lacks (STIX has no APL quad, for one).
FALLBACK = ['/usr/share/fonts/gnu-free/FreeSerif.otf', '/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
            '/Library/Fonts/Arial Unicode.ttf']


def font(kind, size, text=''):
    """The first installed font of `kind` that draws every character of `text`."""
    for path in [p for p in FONTS[kind]+FALLBACK if Path(p).is_file()]:
        f = ImageFont.truetype(path, size)
        if all(c.isspace() or f.getmask(c).getbbox() for c in text):
            return f
    raise SystemExit(f'no installed font draws {text!r}: install GNU FreeFont, or STIX and Arial Unicode')


def main():
    keys = json.loads((ROOT/'models/2741-keyboard.json').read_text())['keys']
    if len(keys) > 64:
        raise SystemExit(f'{len(keys)} keys do not fit the 8 x 8 legend atlas')
    image = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    ink = (231, 229, 215, 255)
    for i, key in enumerate(keys):
        x, y = (i % 8)*128+64, (i//8)*128+64
        lines = key['legend'].splitlines()
        if len(lines) == 2:
            d.text((x, y-27), lines[0], font=font('symbol', 46, lines[0]), fill=ink, anchor='mm')
            d.text((x, y+24), lines[1], font=font('italic', 58, lines[1]), fill=ink, anchor='mm')
        elif lines:
            d.text((x, y), lines[0], font=font('symbol', 28 if len(lines[0]) > 2 else 54, lines[0]), fill=ink, anchor='mm')
    out = ROOT/'textures/2741-apl-keyboard.png'
    image.save(out, optimize=True)
    print(f'{len(keys)} 2741 key legends -> {out.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
