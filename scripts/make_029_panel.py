# /// script
# dependencies = ["pillow>=11"]
# ///
"""IBM 029 printed parts from the lcm (mabel) and waelder photos.

textures/029-switch-panel.png   three-field operator panel: grey | brushed steel | grey,
                                switch slots' ON marks and legends (positions in
                                build_029's PANEL_SWITCHES, as fractions of the panel)
textures/029-stacker-scale.png  the stacker's 0-500 card-count scale
and the MC key (blue, top row) in textures/029-keyboard-legends.png, tile 5.
"""
from pathlib import Path
import json
import random
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'textures'
FONTS = ['/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/gnu-free/FreeSans.otf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']


def font(size):
    for f in FONTS:
        if Path(f).is_file():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


# Panel fields and switches, as fractions of the panel width (left to right).
FIELDS = [0, .222, .769, 1]
SWITCHES = [(.183, 'AUTO\nSKIP\nDUP'), (.390, 'PROG\nSEL'), (.458, 'AUTO\nFEED'),
            (.528, 'PRINT'), (.600, 'LZ\nPRINT'), (.870, 'CLEAR')]
W, H = 1024, 236
rng = random.Random(29)
im = Image.new('RGB', (W, H))
d = ImageDraw.Draw(im)
for i, (a, b) in enumerate(zip(FIELDS, FIELDS[1:])):
    x0, x1 = int(a*W), int(b*W)
    base = (168, 172, 168) if i == 1 else (139, 143, 140)
    d.rectangle((x0, 0, x1, H), fill=base)
    # Horizontal brushing: fine streaks, stronger on the steel centre field.
    for _ in range(900 if i == 1 else 300):
        y = rng.randrange(H); length = rng.randrange(20, 160); x = rng.randrange(x0, x1)
        k = rng.randrange(-14, 15) if i == 1 else rng.randrange(-6, 7)
        d.line((x, y, min(x+length, x1), y), fill=tuple(max(0, min(255, c+k)) for c in base))
    if i:
        d.line((x0, 0, x0, H), fill=(40, 42, 40), width=4)
d.rectangle((0, 0, W-1, H-1), outline=(60, 62, 60), width=3)
small, legend = font(17), font(19)
for u, text in SWITCHES:
    x = int(u*W)
    d.rounded_rectangle((x-9, 62, x+9, 112), 4, fill=(18, 19, 18))
    d.text((x, 44), 'ON', font=small, fill=(30, 32, 30), anchor='mm')
    d.multiline_text((x, 120), text, font=legend, fill=(30, 32, 30), anchor='ma', align='center', spacing=2)
im.save(OUT/'029-switch-panel.png', optimize=True)

im = Image.new('RGB', (96, 512), (226, 226, 220))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 95, 511), outline=(120, 122, 118), width=3)
for i in range(51):
    y = 490-i*9.4
    d.line((50, y, 50+(26 if i % 5 == 0 else 14), y), fill=(30, 30, 30), width=2)
    if i % 5 == 0 and i:
        d.text((44, y), str(i*10), font=font(16), fill=(30, 30, 30), anchor='rm')
d.rectangle((52, 90, 76, 112), fill=(20, 20, 20))
im.save(OUT/'029-stacker-scale.png', optimize=True)

# MC: the blue top-row key between the lozenge key and DUP (photos and righto.com).
keys = json.loads((ROOT/'models/029-keyboard.json').read_text())['keys']
index = next(i for i, k in enumerate(keys) if k['legend'] == 'MC')
atlas = Image.open(OUT/'029-keyboard-legends.png').convert('RGBA')
x, y = index % 8*128, index//8*128
atlas.paste((0, 0, 0, 0), (x, y, x+128, y+128))
ImageDraw.Draw(atlas).text((x+64, y+64), 'MC', font=font(29), fill=(238, 242, 237, 255), anchor='mm')
atlas.save(OUT/'029-keyboard-legends.png', optimize=True)
print('029 switch panel, stacker scale and MC legend written')
