# /// script
# dependencies = ["pillow>=11"]
# ///
"""Apply the spot-feedback print changes to the vendored textures (console-3D only).

scripts/make_5100_legends.py regenerates every atlas, but it needs the Linux
FreeSans font that s5100-3D builds with; so this redraws only the prints the fixes change, with macOS fonts, and
leaves the others byte-identical to the source commit:
  5100-key-legends.png / 5100-gray-key-legends.png  redrawn: larger bold legends,
                                                    SHIFT cell -> outline arrow
  5100-switch-print.png                             BASIC/APL legends removed
  5100-cartridge-label.png                          new (macOS Helvetica here)
Idempotent: run it after copying the source textures.

The switch-print edit paints over the source image, so it needs the source PNG.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE/'textures'
PANEL = tuple(json.loads((HERE/'models/presentation-palette.json').read_text())['front_panel_srgb'])
FONT = '/System/Library/Fonts/Helvetica.ttc'
def font(n): return ImageFont.truetype(FONT, n)

labels = json.loads((OUT/'5100-key-legends.json').read_text())
# Key atlases are redrawn whole (larger, bolder legends), as make_5100_legends.py
# now draws them with FreeSansBold; here Arial Bold, with Arial Unicode for glyphs
# Arial Bold lacks (arrows, minus).
BOLD = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 64)
def has_glyphs(path, text):
    f = ImageFont.truetype(path, 40); missing = f.getmask('\uffff').getbbox()
    return all(f.getmask(ch).getbbox() != missing or ch == ' ' for ch in text)
def bold(n, text):
    path = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    return ImageFont.truetype(path if has_glyphs(path, text) else '/System/Library/Fonts/Supplemental/Arial Unicode.ttf', n)
secondary = {'Q': 'CLEAR', 'W': 'L CONT', 'E': 'R CONT', 'R': 'TAB', 'T': 'LIM', 'Y': 'LOAD', 'U': 'REWIND', 'I': 'SIZE', 'O': 'SAVE', 'P': 'L OFF', 'A': '?', 'S': 'LIST', 'D': 'DEL', 'F': 'OUT', 'G': 'IN', 'H': 'BRANCH', 'J': 'STOP', 'K': 'RUN', 'L': 'PRINT', 'Z': 'MARK', 'X': 'ERASE', 'C': 'INPUT', 'V': 'VERIFY'}
im = Image.new('RGBA', (1024, 1280), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
for i, label in enumerate(labels):
    x, y = (i % 8)*128+64, (i//8)*128+48
    size = 30 if len(label) > 2 else 64
    while d.textlength(label, font=bold(size, label)) > 116:  # stay inside the 128 px cell
        size -= 1
    d.text((x, y), label, font=bold(size, label), fill=(24, 26, 27, 255), anchor='mm')
    if label in secondary:
        d.text((x, y+52), secondary[label], font=bold(18, secondary[label]), fill=(30, 32, 32, 255), anchor='mm')
idx = labels.index('SHIFT')
x0, y0 = (idx % 8)*128, (idx//8)*128
d.rectangle((x0, y0, x0+127, y0+127), fill=(0, 0, 0, 0))
cx, cy = x0+64, y0+60
pts = [(cx, cy-34), (cx+32, cy), (cx+14, cy), (cx+14, cy+30), (cx-14, cy+30), (cx-14, cy), (cx-32, cy)]
d.line(pts+[pts[0]], fill=(39, 42, 43, 255), width=7, joint='curve')
im.save(OUT/'5100-key-legends.png', optimize=True)
gray = Image.new('RGBA', im.size, (235, 235, 224, 255)); gray.putalpha(im.getchannel('A'))
gray.save(OUT/'5100-gray-key-legends.png', optimize=True)

im = Image.open(OUT/'5100-switch-print.png').convert('RGB'); d = ImageDraw.Draw(im)
d.rectangle((700, 35, 900, 80), fill=PANEL); d.rectangle((700, 275, 900, 320), fill=PANEL)
im.save(OUT/'5100-switch-print.png', optimize=True)

im = Image.new('RGB', (1024, 96), (22, 24, 24)); d = ImageDraw.Draw(im)
d.text((40, 48), 'IBM Data Cartridge', font=font(54), fill=(178, 182, 180), anchor='lm')
for y in (28, 46, 64):
    d.rectangle((850, y, 990, y+6), fill=(120, 124, 122))  # fine print, unreadable in the photo
im.save(OUT/'5100-cartridge-label.png', optimize=True)
print('patched', OUT)
