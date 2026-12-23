# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11"]
# ///
"""TRS-80 Model I stock key legends and keyboard badge strip.

textures/trs80-key-legends.png: an 8 x 8 atlas, one cell per distinct legend of
models/trs80-keyboard.json (its `cell` field). Each legend is drawn at the aspect
of its keytop, then squeezed into the square cell, so wide keys are not stretched.
Arrows are drawn as shapes (no font dependency). Stock legends only: the photo's
add-on word-processor labels are deliberately left off.

textures/trs80-cpu-badge.png: the strip above the number row on the keypad
Model I (binarysequence photo): Radio Shack plate | TRS-80 | MICROCOMPUTER SYSTEM.

Fonts: GNU FreeFont where installed (Linux), else Arial (macOS).
uv run this file.
"""
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'textures'
BOLD = ['/usr/share/fonts/gnu-free/FreeSansBold.otf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf']
BOLD_ITALIC = ['/usr/share/fonts/gnu-free/FreeSansBoldOblique.otf', '/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf']
LEGEND = (250, 246, 218, 255)
DARK = (18, 18, 16, 255)
CELL = 128
KEY_DEPTH = .012  # keytop depth in meters (scene: .016 base - .004)


def font(paths, size):
    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    raise SystemExit('no font found: ' + ', '.join(paths))


def arrow(d, cx, cy, size, direction, fill):
    s = size / 2
    shaft = s * .22
    head = s * .55
    pts = {'→': [(-s, -shaft), (s - head, -shaft), (s - head, -head), (s, 0), (s - head, head), (s - head, shaft), (-s, shaft)]}
    base = pts['→']
    rot = {'→': lambda x, y: (x, y), '←': lambda x, y: (-x, y), '↑': lambda x, y: (y, -x), '↓': lambda x, y: (y, x)}[direction]
    d.polygon([(cx + rot(x, y)[0], cy + rot(x, y)[1]) for x, y in base], fill=fill)


def legend_cell(text, width_m, ivory):
    aspect = max(1.0, (width_m - .004) / KEY_DEPTH)
    w = round(CELL * aspect)
    im = Image.new('RGBA', (w, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = DARK if ivory else LEGEND
    lines = text.split('\n')
    if text in ('↑', '↓', '←', '→'):
        arrow(d, w / 2, CELL / 2, 84, text, fill)
    elif len(lines) == 2:
        f = font(BOLD, 46)
        d.text((w / 2, CELL / 2 - 27), lines[0], font=f, fill=fill, anchor='mm')
        d.text((w / 2, CELL / 2 + 26), lines[1], font=f, fill=fill, anchor='mm')
    elif len(text) > 1:
        # Ivory ENTER keys: larger, dark legend so the keypad ENTER reads.
        d.text((w / 2, CELL / 2 - 14 if not ivory else CELL / 2 - 18), text, font=font(BOLD, 34 if ivory else 32), fill=fill, anchor='mm')
    else:
        # Keypad digits (and the shared slashed zero) are printed larger, as on the photo.
        size = 80 if text.isdigit() or text == 'Ø' else 70
        d.text((w / 2, CELL / 2), text, font=font(BOLD, size), fill=fill, anchor='mm')
    # Solid legend color everywhere, shape in alpha only: smaller PNG, no dark fringes.
    alpha = im.resize((CELL, CELL), Image.LANCZOS).getchannel('A')
    cell = Image.new('RGBA', (CELL, CELL), fill)
    cell.putalpha(alpha)
    return cell


def legends():
    keys = json.loads((ROOT / 'models/trs80-keyboard.json').read_text())['keys']
    pitch = .019
    atlas = Image.new('RGBA', (CELL * 8, CELL * 8), LEGEND[:3] + (0,))
    done = set()
    for key in keys:
        if 'cell' not in key or key['cell'] in done:
            continue
        done.add(key['cell'])
        cell = legend_cell(key['legend'], key['width'] * pitch - .002, key['ivory'])
        atlas.paste(cell, ((key['cell'] % 8) * CELL, (key['cell'] // 8) * CELL))
    # Two legend colors times alpha levels: a 32-color palette PNG keeps the GLB in budget.
    atlas.quantize(colors=32, method=Image.Quantize.FASTOCTREE).save(OUT / 'trs80-key-legends.png', optimize=True)


def badge_strip():
    # Aspect of the 110 x 8 mm strip in trs80_scene.py (step 053 fit: about 7 mm deep).
    W, H = 1100, 80
    im = Image.new('RGB', (W, H), (150, 152, 148))
    d = ImageDraw.Draw(im)
    silver = (205, 207, 200)
    black = (22, 23, 23)
    white = (236, 236, 226)
    d.rectangle((0, 0, W - 1, H - 1), outline=(95, 97, 94), width=2)
    # Left: the Radio Shack logo plate, black with a bright rim.
    d.rectangle((8, 6, 352, H - 7), fill=black, outline=silver, width=5)
    d.text((180, H / 2), 'Radio Shack', font=font(BOLD_ITALIC, 36), fill=white, anchor='mm')
    # Middle: TRS-80, dark italic letters straight on the strip.
    d.text((505, H / 2), 'TRS-80', font=font(BOLD_ITALIC, 44), fill=(40, 41, 40), anchor='mm')
    # Right: MICROCOMPUTER / SYSTEM plate.
    d.rectangle((668, 6, W - 9, H - 7), fill=black, outline=silver, width=5)
    f = font(BOLD, 24)
    d.text((W - 220, H / 2 - 13), 'MICROCOMPUTER', font=f, fill=white, anchor='mm')
    d.text((W - 220, H / 2 + 13), 'SYSTEM', font=f, fill=white, anchor='mm')
    im.quantize(colors=32).save(OUT / 'trs80-cpu-badge.png', optimize=True)


def main():
    OUT.mkdir(exist_ok=True)
    legends()
    badge_strip()
    print('TRS-80 stock key legends and keyboard badge strip generated')


if __name__ == '__main__':
    main()
