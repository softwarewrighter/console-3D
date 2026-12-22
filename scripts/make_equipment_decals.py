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
# The 3279 and MacBook screens are blank (spot feedback 2026-12-22): no screen artwork.
im=Image.new('RGB',(128,80),(28,29,30));d=ImageDraw.Draw(im);d.text((64,40),'IBM',font=font(53),fill=(180,185,183),anchor='mm');im.save(OUT/'3279-badge.png',optimize=True)
im=Image.new('RGB',(1600,900),(43,95,81));d=ImageDraw.Draw(im)
def xy(x,y):return ((x/.09+.5)*1600,(.5-y/.05)*900)
def line(points,col=(22,65,53),w=3):d.line([xy(*p) for p in points],fill=col,width=w,joint='curve')
for i in range(30):
 y=-.011+i*.00065
 line([(-.010,y),(-.001,y),(.008+i*.00024,y+.009),(.025+i*.00016,y+.009),(.031+i*.00016,y+.002)],w=3)
for i in range(16):
 x=-.029+i*.0010
 line([(x,.010),(x,.014+i*.00023),(-.010+i*.0006,.020),(.020+i*.0007,.020)],w=3)
for i in range(14):
 x=-.030+i*.0010;line([(x,-.010),(x,-.017-i*.00020),(-.037-i*.00015,-.017-i*.00020),(-.043,-.018+i*.00065)],w=3)
for i in range(7):line([(-.043,.012-i*.00254),(-.035,.012-i*.00254),(-.030,.007-i*.0012)],w=5)
for ix in range(27):
 for iy in range(13):
  if (ix*13+iy*7)%17==0:
   x=-.040+ix*.003;y=-.021+iy*.0035;px,py=xy(x,y);d.ellipse((px-2,py-2,px+2,py+2),fill=(176,175,121))
d.text(xy(.024,.020),'COR24-TB',font=font(54),fill=(211,231,222));d.text(xy(-.043,-.021),'makerlisp.com',font=font(35),fill=(211,231,222))
for label,x,y in [('U1',-.032,.013),('U2',.027,-.001),('U3',-.022,.021),('S1',-.006,.023),('S2',.012,.023),('J5',.026,-.022),('C17',.002,.005),('C16',.002,-.002),('C15',.002,-.011),('R6',-.005,-.018)]:d.text(xy(x,y),label,font=font(25),fill=(206,223,209))
im.save(OUT/'cor24-top-artwork.png',optimize=True)
im=Image.new('RGB',(512,512),(31,34,38));d=ImageDraw.Draw(im);d.text((256,170),'LATTICE',font=font(64),fill=(123,131,128),anchor='mm');d.multiline_text((256,300),'LCMXO2280C\n5TN144C',font=font(38),fill=(123,131,128),anchor='mm',align='center');im.save(OUT/'cor24-fpga-label.png',optimize=True)
im=Image.new('RGB',(768,384),(20,23,25));d=ImageDraw.Draw(im);d.text((110,190),'ISSI',font=font(90),fill=(158,164,160),anchor='mm');d.multiline_text((460,190),'IS61WV1024\nSRAM',font=font(46),fill=(158,164,160),anchor='mm',align='center');im.save(OUT/'cor24-sram-label.png',optimize=True)
print('Equipment badge, speaker and PCB artwork generated')
im=Image.new('RGB',(128,768),(137,145,151));d=ImageDraw.Draw(im)
for y in range(5,765,8):
 for x in range(5,125,8):d.ellipse((x,y,x+2,y+2),fill=(31,35,38))
im.save(OUT/'macbook-speakers.png',optimize=True)
