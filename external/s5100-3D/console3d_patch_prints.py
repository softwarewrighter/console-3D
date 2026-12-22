# /// script
# dependencies = ["pillow>=11"]
# ///
"""Apply the spot-feedback print changes to the vendored textures (console-3D only).

scripts/make_5100_legends.py regenerates every atlas, but it needs the Linux
FreeSans font that s5100-3D builds with; regenerating here would change every
legend's lettering. This edits only what the fixes change, with the same
drawing code, so the other prints stay byte-identical to the source commit:
  5100-key-legends.png / 5100-gray-key-legends.png  SHIFT cell -> outline arrow
  5100-switch-print.png                             BASIC/APL legends removed
  5100-cartridge-label.png                          new (macOS Helvetica here)
Idempotent: run it after copying the source textures.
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
idx = labels.index('SHIFT')
im = Image.open(OUT/'5100-key-legends.png').convert('RGBA'); d = ImageDraw.Draw(im)
x0, y0 = (idx % 8)*128, (idx//8)*128
d.rectangle((x0, y0, x0+127, y0+127), fill=(0, 0, 0, 0))
cx, cy = x0+64, y0+60
pts = [(cx, cy-34), (cx+32, cy), (cx+14, cy), (cx+14, cy+30), (cx-14, cy+30), (cx-14, cy), (cx-32, cy)]
d.line(pts+[pts[0]], fill=(39, 42, 43, 255), width=5, joint='curve')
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
