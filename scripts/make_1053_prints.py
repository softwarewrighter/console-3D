# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11"]
# ///
"""The 1053's own printed textures, from spot-the-differences feedback
2026-12-22 ("fix more differences"): both museum photos show a dark carrier
scale with white marks, and white TAB, SPACE and RETURN labels on the three
blue keys. GNU FreeFont where installed (Linux), else Arial (macOS).

  uv run scripts/make_1053_prints.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'textures'
BOLD = ['/usr/share/fonts/gnu-free/FreeSansBold.otf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf']
INK = (232, 232, 222)


def font(size):
    for path in BOLD:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    raise SystemExit('no bold sans font: install GNU FreeFont, or use macOS with Arial')


def scale():
    """The carrier scale: same layout as 1053-carrier-scale.png, light on dark."""
    image = Image.new('RGB', (2048, 64), (26, 29, 31))
    d = ImageDraw.Draw(image)
    f = font(21)
    for i in range(131):
        x = 18+i/130*(2048-36)
        d.line([(x, 3), (x, 23 if i % 5 == 0 else 15)], fill=INK, width=2)
        if i % 5 == 0:
            d.text((x, 45), str(i), font=f, fill=INK, anchor='mm')
    image.save(OUT/'1053-carrier-scale-dark.png', optimize=True)


def key_labels():
    """Three cells, left to right: TAB, SPACE, RETURN, white on clear."""
    image = Image.new('RGBA', (768, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for i, label in enumerate(('TAB', 'SPACE', 'RETURN')):
        d.text((128+i*256, 128), label, font=font(44 if len(label) < 6 else 38), fill=INK+(255,), anchor='mm')
    image.save(OUT/'1053-key-labels.png', optimize=True)


if __name__ == '__main__':
    scale()
    key_labels()
    print('Wrote textures/1053-carrier-scale-dark.png and textures/1053-key-labels.png')
