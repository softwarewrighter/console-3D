# /// script
# dependencies = ["pillow>=11"]
# ///
"""Small original artwork for the 3279 and COR24-TB procedural studies."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures';OUT.mkdir(exist_ok=True)
FONT='/usr/share/fonts/gnu-free/FreeSans.otf'
def font(n):return ImageFont.truetype(FONT,n)
# 3279 knob faces (spot feedback 2026-12-28, note 143125): the printed symbols
# of the two bezel knobs, traced from the rcsri photo (the knob as it stood
# there; the finnegan photo shows the same symbols turned). Upper knob: audible
# alarm volume (a bell with its sound stroke); lower: brightness (a sun, open
# ring and 8 rays). Ivory on the knob's black; u,v in knob radii, v down.
def knob_face(filename,strokes,ring=None,rays=None):
 S=1024;im=Image.new('RGB',(S,S),(31,33,35));d=ImageDraw.Draw(im);ink=(206,199,176)
 px=lambda u,v:((.5+u*.53)*S,(.5+v*.53)*S);wide=lambda t:max(1,round(t*.53*S))
 for pts,t in strokes:
  d.line([px(*q) for q in pts],fill=ink,width=wide(t),joint='curve')
  for q in pts[::len(pts)-1]:x,y=px(*q);r=wide(t)/2;d.ellipse((x-r,y-r,x+r,y+r),fill=ink)
 if ring:
  r,t=ring;x0,y0=px(-r,-r);x1,y1=px(r,r);d.ellipse((x0,y0,x1,y1),outline=ink,width=wide(t))
 if rays:
  r0,r1,t,n,phase=rays
  for i in range(n):
   a=math.radians(phase+i*360/n);d.line([px(r0*math.sin(a),-r0*math.cos(a)),px(r1*math.sin(a),-r1*math.cos(a))],fill=ink,width=wide(t))
 im.resize((256,256),Image.LANCZOS).save(OUT/filename,optimize=True)
def bell():
 # Crop px of the rcsri knob (face centre 332,364, radius 300), to knob radii.
 k=lambda *q:[((x-332)/300,(y-364)/300) for x,y in q]
 rim=k((275,545),(470,375));(ax,ay),(bx,by)=rim;mx,my=(ax+bx)/2,(ay+by)/2;hx,hy=(bx-ax)/2,(by-ay)/2
 bowl=[(mx+hx*math.cos(a)-hy*math.sin(a),my+hy*math.cos(a)+hx*math.sin(a)) for a in [math.pi*i/24 for i in range(25)]]
 return [(rim,.13),(bowl,.13),(k((430,160),(330,240),(430,370)),.13),(k((100,465),(190,405),(300,478)),.13)]
knob_face('3279-knob-alarm.png',bell())
knob_face('3279-knob-brightness.png',[],ring=(.48,.11),rays=(.62,.82,.10,8,22.5))
if not Path(FONT).exists():raise SystemExit('3279 knob faces generated; '+FONT+' is missing, so the lettered artwork was not regenerated')
# The 3279 and MacBook screens are blank (spot feedback 2026-12-22): no screen artwork.
im=Image.new('RGB',(128,80),(28,29,30));d=ImageDraw.Draw(im);d.text((64,40),'IBM',font=font(53),fill=(180,185,183),anchor='mm');im.save(OUT/'3279-badge.png',optimize=True)
# The COR24-TB board artwork (traces routed between the part pads) is made by
# make_cor24_artwork.py (spot feedback 2026-12-28).
im=Image.new('RGB',(512,512),(31,34,38));d=ImageDraw.Draw(im);d.text((256,170),'LATTICE',font=font(64),fill=(123,131,128),anchor='mm');d.multiline_text((256,300),'LCMXO2280C\n5TN144C',font=font(38),fill=(123,131,128),anchor='mm',align='center');im.save(OUT/'cor24-fpga-label.png',optimize=True)
im=Image.new('RGB',(768,384),(20,23,25));d=ImageDraw.Draw(im);d.text((110,190),'ISSI',font=font(90),fill=(158,164,160),anchor='mm');d.multiline_text((460,190),'IS61WV1024\nSRAM',font=font(46),fill=(158,164,160),anchor='mm',align='center');im.save(OUT/'cor24-sram-label.png',optimize=True)
print('Equipment badge, speaker and PCB artwork generated')
im=Image.new('RGB',(128,768),(137,145,151));d=ImageDraw.Draw(im)
for y in range(5,765,8):
 for x in range(5,125,8):d.ellipse((x,y,x+2,y+2),fill=(31,35,38))
im.save(OUT/'macbook-speakers.png',optimize=True)
