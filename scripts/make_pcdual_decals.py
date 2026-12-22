# /// script
# dependencies = ["pillow>=11"]
# ///
"""IBM PC keyboard legends and IBM badge; no photo projection."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures';OUT.mkdir(exist_ok=True)
FONT='/usr/share/fonts/gnu-free/FreeMonoBold.otf'
def font(size):return ImageFont.truetype(FONT,size)
# Model F style 83-key layout: function block, main block, and keypad.
keys=[]
def add(label,x,y,w=1,h=1,tone='ivory'):keys.append(dict(legend=label,x=x,y=y,width=w,height=h,tone=tone))
pitch=.019
for row in range(5):
 for col in range(2):add('F'+str(row*2+col+1),-.218+col*pitch,.046-row*pitch,tone='gray')
rows=[['Esc','1 !','2 @','3 #','4 $','5 %','6 ^','7 &','8 *','9 (','0 )','- _','= +','Bksp'],['Tab','Q','W','E','R','T','Y','U','I','O','P','[ {','] }'],['Ctrl','A','S','D','F','G','H','J','K','L','; :',"\' \'",'Enter'],['Shift','\\ |','Z','X','C','V','B','N','M',', <','. >','/ ?','Shift']]
for row,labels in enumerate(rows):
 for j,label in enumerate(labels):add(label,-.160+j*pitch+(.003 if row==2 else 0),.046-row*pitch,1.05 if label in ('Shift','Enter','Bksp') else .94,tone='gray' if len(label)>3 else 'ivory')
add('Alt',-.151,-.035,1.2,tone='gray');add('Space',-.027,-.035,10.1);add('Caps',.090,-.035,1.1,tone='gray')
for row,labels in enumerate([['Num','Scroll','-'],['7 Home','8 ↑','9 PgUp'],['4 ←','5','6 →'],['1 End','2 ↓','3 PgDn'],['0 Ins','. Del','+']]):
 for j,label in enumerate(labels):add(label,.145+j*pitch,.046-row*pitch,.94,tone='gray' if row==0 else 'ivory')
add('PrtSc',.113,.046,.94,tone='gray');add('*',.113,.027,.94)
# 83 separate physical keycaps; exact wide-key outlines remain provisional.
(ROOT/'models/pcdual-keyboard.json').write_text(json.dumps({'pitch_m':pitch,'keys':keys,'status':'Model F style, photo-led; exact 83-key geometry remains provisional'},indent=2)+'\n')
im=Image.new('RGBA',(1024,2048));d=ImageDraw.Draw(im)
for i,k in enumerate(keys):
 label=k['legend'];lines=label.split(' ',1) if ' ' in label and label!='Space' else [label]
 x=i%8*128+64;y=i//8*128+64
 if label=='Space':continue
 for j,line in enumerate(lines):d.text((x,y+(j-(len(lines)-1)/2)*38),line,font=font(20 if len(line)>3 else 33),fill=(28,31,30,255),anchor='mm')
im.save(OUT/'pcdual-key-legends.png',optimize=True)
im=Image.new('RGB',(256,256),(136,145,138));d=ImageDraw.Draw(im)
d.text((128,86),'IBM',font=font(106),fill=(25,34,35),anchor='mm')
for y in range(35,133,8):d.rectangle((0,y,255,y+2),fill=(136,145,138))
d.text((128,170),'Personal',font=font(28),fill=(25,34,35),anchor='mm');d.text((128,202),'Computer',font=font(28),fill=(25,34,35),anchor='mm')
im.save(OUT/'pcdual-ibm-badge.png',optimize=True)
# The two CRT artworks were removed 2026-12-22: screens are blank glass
# (user decision); a viewer textures them at run time.
print('Generated keyboard legends and IBM badge textures')
