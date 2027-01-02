# /// script
# dependencies = ["pillow>=11"]
# ///
"""COR24-TB board artwork: copper routed between the modelled component pads.

Spot feedback 2026-12-28 (note 145303): the traces must run between the real
pads and pins of the board's components, not be random lines. Every route here
was traced by hand from the top photo (references/cor24-photo.jpg), rectified
to the board plane with its four corners, and is drawn as vector geometry: no
photo pixels are used. Coordinates are board millimetres in the model frame
(centre 0,0; x right, y away from the viewer; laminate 90 x 50 mm), the same
numbers build_cor24() in equipment_scene.py uses for the parts.

The board is a copper pour under green solder mask. Traces are copper of the
pour's colour, set off by dark clearance gaps, so buses read as dark bands of
pale lines (as in the photo). Each trace ends on a pad, pin or via.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math,json,sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures'
# The plate carrying this texture is 89 x 49 mm (pc_plate in build_cor24).
PW,PH=89.0,49.0;PX=20;SS=2  # 20 px/mm output, drawn at 2x and reduced
FONTS=['/usr/share/fonts/gnu-free/FreeSans.otf','/System/Library/Fonts/Supplemental/Arial.ttf']
POUR=(50,100,90);GAP=(21,64,58);TIN=(178,181,172);HOLE=(24,30,28);SILK=(211,231,222)
TRACE=.22;CLEAR=.15;POWER=.42

# ---- component geometry (must match build_cor24) ----
FX,FY=-19.8,-2.25           # Lattice LQFP-144, 0.5 mm pitch, 36 a side
def fpga(side,i):
    p=-8.75+.5*i
    return {'E':(FX+11.4,FY+8.75-.5*i),'W':(FX-11.4,FY+8.75-.5*i),'N':(FX+p,FY+11.4),'S':(FX+p,FY-11.4)}[side]
SX,SY,SP=16.4,-7.7,.83      # ISSI TSOP-II 44, 22 a side
def sram(side,k,inner=False):
    x=SX+(k-10.5)*SP
    if inner:return (x,SY+(4.9 if side=='T' else -4.9))
    return (x,SY+6.35 if side=='T' else SY-6.35)
HEADERS={'J2':[(-44.0,2.7+2.54*i) for i in range(4)],'J3':[(-44.0,-17.5+2.54*i) for i in range(6)],
         'JB':[(-41.5+2.54*i,-23.2) for i in range(6)],'J5':[(27.8+2.54*i,-23.2) for i in range(6)]}
def hdr(name,i):return HEADERS[name][i]
# Two-terminal parts: centre, axis ('h' pads left/right, 'v' pads below/above), pad spacing.
PASSIVES={'C1':(-29.0,18.5,'v',2.4),'R1':(-25.8,18.0,'v',1.7),'C2':(-13.4,17.0,'v',2.6),
 'D1':(-11.6,21.05,'h',1.9),'R2':(-7.25,16.8,'v',1.7),'D3':(1.5,17.45,'h',1.7),'D2':(5.3,21.0,'h',1.7),
 'R3':(6.7,18.3,'v',1.7),'R4':(14.9,15.9,'h',1.9),'C4':(20.15,15.85,'h',1.7),
 'C7':(-23.6,12.1,'v',2.0),'C6':(-20.9,12.1,'v',2.0),'C5':(-16.75,12.1,'v',2.0),
 'C8':(-34.75,2.42,'h',1.6),'C3':(-34.45,-3.55,'h',1.6),'C10':(-34.7,-6.6,'h',1.6),
 'C17':(-3.3,2.73,'h',1.6),'C16':(-3.4,-3.24,'h',1.6),'C15':(-3.45,-12.15,'h',1.6),
 'C18':(15.75,2.4,'h',1.6),'C19':(16.75,-17.0,'h',1.6),
 'C11':(-24.4,-17.6,'v',1.7),'C12':(-20.6,-16.0,'v',1.9),'C13':(-15.35,-16.1,'v',1.9),
 'C14':(-21.0,-22.9,'h',1.6),'R6':(-1.8,-19.4,'h',1.7),'R5':(1.4,-20.5,'v',1.7)}
def pad(name,end):
    """end 0: left / bottom pad, 1: right / top pad."""
    x,y,axis,s=PASSIVES[name];d=(end-.5)*s
    return (x+d,y) if axis=='h' else (x,y+d)
U3=(-19.7,18.6);U3_PINS=[(-22.05,16.0),(-19.7,16.0),(-17.35,16.0)];U3_TAB=(-19.7,21.7)  # SOT-223
U4=(-12.6,-21.4)            # TSSOP-8 (L14 on the silkscreen), leads on the left and right
def u4(side,i):return (U4[0]+(-2.45 if side=='L' else 2.45),U4[1]+.975-.65*i)
S1,S2=(-3.2,21.2),(14.15,21.2)   # tact switches; SMD leads 4.0 mm either side
X1=[(-6.9,-22.3),(-4.15,-22.3),(-.9,-22.3)]   # blue 3-pin ceramic resonator
USB=(-38.0,21.5)

traces=[];vias=[];pads=[];bare=[]
def T(points,w=TRACE):traces.append(([tuple(p) for p in points],w))
def V(x,y,r=.32):vias.append((x,y,r))

# ---- pads drawn under the parts (mostly hidden by leads and bodies) ----
for side in 'NESW':
    for i in range(36):
        x,y=fpga(side,i);cx,cy=((x-.7*(1 if side=='E' else -1)),y) if side in 'EW' else (x,y-.7*(1 if side=='N' else -1))
        pads.append(('rect',cx,cy,1.5 if side in 'EW' else .28,.28 if side in 'EW' else 1.5))
for side in 'TB':
    for k in range(22):
        x,y=sram(side,k);pads.append(('rect',x,y-.6 if side=='T' else y+.6,.45,1.4))
for name,pins in HEADERS.items():
    for x,y in pins:pads.append(('ring',x,y,.85,.5))
for n,(x,y,axis,s) in PASSIVES.items():
    w,h=(.75,1.05) if axis=='h' else (1.05,.75)
    if n in ('C1','C2'):w,h=1.5,1.1
    for e in (0,1):px,py=pad(n,e);pads.append(('rect',px,py,w,h))
for x,y in U3_PINS:pads.append(('rect',x,y,1.0,1.9))
pads.append(('rect',U3_TAB[0],U3_TAB[1],3.4,2.8))
for side in 'LR':
    for i in range(4):x,y=u4(side,i);pads.append(('rect',x,y,1.0,.38))
for s in (S1,S2):
    for dx in (-4.0,4.0):pads.append(('rect',s[0]+dx,s[1],1.3,1.1))
for x,y in X1:pads.append(('rect',x,y,.9,1.6))
pads.append(('rect',-32.3,17.1,2.6,1.4));pads.append(('rect',-32.3,23.7,2.6,1.4))  # tantalum by the USB
for i in range(5):pads.append(('rect',USB[0]-1.6+.8*i,16.6,.45,1.3))
for dx in (-3.7,3.7):pads.append(('rect',USB[0]+dx,17.2,1.8,1.9))

def jog(a,b,first='h'):
    """a to b: straight along one axis, then 45 degrees."""
    (ax,ay),(bx,by)=a,b;dx,dy=bx-ax,by-ay
    if abs(abs(dx)-abs(dy))<1e-6 or dx==0 or dy==0:return [a,b]
    if first=='h':
        if abs(dx)>abs(dy):return [a,(bx-math.copysign(abs(dy),dx),ay),b]
        return [a,(ax,by-math.copysign(abs(dx),dy)),b]
    if abs(dy)>abs(dx):return [a,(ax,by-math.copysign(abs(dx),dy)),b]
    return [a,(bx-math.copysign(abs(dy),dx),ay),b]

# ==== East of the FPGA: the SRAM bus (photo: pitch 0.48 mm) ====
# North-east corner: six north pins rise and turn east, outermost highest.
hi=[13.45,12.95,12.45,11.95,11.45,10.95]
for j,i in enumerate(range(30,36)):
    x,y=fpga('N',i);h=hi[j];T([(x,y),(x,h-1.0),(x+1.0,h),(-7.2+.18*j,h)]+([] if j<2 else [(-7.2+.18*j+(h-[9.80,9.32,8.82,8.35][j-2]),[9.80,9.32,8.82,8.35][j-2])]))
# A1: to the via above the bus; A2: to the R4 / C4 / S2 junction.
T([(-7.2,13.45),(3.9,13.45),(4.53,14.02)]);V(4.53,14.02)
T([(-7.02,12.95),(-6.87,12.80),(16.4,12.80),(17.9,14.3),(17.9,20.4),(S2[0]+4.0,21.2)])
# B: four from the north pins and three from the top east pins, to SRAM top pins 13..19.
B=[9.80,9.32,8.82,8.35,7.88,7.40,6.90];starts={}
for j in range(4):starts[j]=-7.2+.18*(j+2)+(hi[j+2]-B[j])   # where the north-pin runs arrive
for n,i in enumerate(range(0,3)):
    x,y=fpga('E',i);yb=B[4+n];T([(x,y),(-7.6,y),(-7.6+(yb-y),yb)]);starts[4+n]=-7.6+(yb-y)
for j,y in enumerate(B):
    # Horizontal to the knee, 45 degrees down, then straight down to the pin.
    k=19-j;jj=6-j;xh=16.9+.27*jj;xk=sram('T',k)[0];yv=y-(xk-xh)
    T([(starts[j],y),(xh,y),(xk,yv),sram('T',k)])
# C: east pins 3..6 rise 0.35 mm and fall to SRAM top pins 5..8.
C=[5.35,4.85,4.35,3.88]
for n,i in enumerate(range(3,7)):
    x,y=fpga('E',i);yc=C[n];k=8-n;xk=sram('T',k)[0]
    T([(x,y),(-7.6,y),(-7.6+(yc-y),yc),(xk-(yc+.2),yc),(xk,-.2),sram('T',k)])
# D upper: east pins 10..12 straight to x ~ 8, then down to SRAM top pins 2..4.
for n,i in enumerate(range(10,13)):
    x,y=fpga('E',i);yd=[1.47,.97,.47][n];k=4-n;xk=sram('T',k)[0]
    T([(x,y),(-7.6,y),(-7.6+(y-yd),yd),(xk-(yd+.2),yd),(xk,-.2),sram('T',k)])
# D lower: east pins 13..17; one to SRAM top pin 0, one to a via, three dive under the SRAM.
for n,i in enumerate(range(13,18)):
    x,y=fpga('E',i);yd=[-.03,-.5,-.97,-1.45,-1.95][n]
    start=[(x,y),(-7.6,y),(-7.6+abs(y-yd),yd)]
    if n==0:xk=sram('T',0)[0];T(start+[(xk,yd),sram('T',0)])
    elif n==1:T(start+[(5.58,yd),(5.85,-.77)]);V(5.85,-.77)
    else:
        yu=[-4.32,-4.80,-5.30][n-2];T(start+[(1.6+.3*(n-2),yd),(1.6+.3*(n-2)+(yd-yu),yu),(SX-8.9+.35*(n-2),yu)]);starts[('u',n-2)]=(SX-8.9+.35*(n-2),yu)
# E: east pins 23..29 step down 0.75 mm and run under the SRAM; E2: pins 32..34 straight in.
for n,i in enumerate(range(23,30)):
    x,y=fpga('E',i);ye=[-5.75,-6.22,-6.72,-7.22,-7.68,-8.18,-8.65][n]
    T([(x,y),(-2.6+.1*n,y),(-2.6+.1*n+(y-ye),ye),(SX-8.9+.35*(n+3),ye)]);starts[('u',n+3)]=(SX-8.9+.35*(n+3),ye)
for n,i in enumerate(range(32,35)):
    x,y=fpga('E',i);T([(x,y),(SX-8.9+.35*(n+10),y)]);starts[('u',n+10)]=(SX-8.9+.35*(n+10),y)
# Under the SRAM body (hidden): to the inner ends of the pins the photo shows unrouted.
under_top=[9,10,12,20,21];under_bot=[4,5,6,7,8,9,11,12]
for u in range(13):
    x,y=starts[('u',u)]
    if u<5:k=under_top[u];px,py=sram('T',k,True)
    else:k=under_bot[u-5];px,py=sram('B',k,True)
    T([(x,y),(px-abs(py-y) if px-abs(py-y)>x else x,y),(px,py)])
# Decoupling: C17 and C16 from east pins through vias; C15 from the last east pin.
for cap,i,yv in (('C17',8,2.65),('C16',20,-3.3)):
    x,y=fpga('E',i);T(jog((x,y),(-5.75,yv)));V(-5.75,yv);T([(-5.75,yv),pad(cap,0)])
x,y=fpga('E',35);T([(x,y),(-7.6,y),(-6.5,-12.1),(-5.75,-12.1)]);V(-5.75,-12.1);T([(-5.75,-12.1),pad('C15',0)])
for cap in ('C17','C16','C15'):
    cx,cy=PASSIVES[cap][:2];bare.append((-7.65,cy-.95,-1.55,cy+.75))
# C18 and C19 to their SRAM pins through vias.
V(16.81,4.23);T([(16.81,4.23),(16.81,2.75),pad('C18',1)]);T([pad('C18',1),(16.9,2.05),sram('T',11)])
V(16.0,-15.0);T([sram('B',10),(16.0,-15.0),(15.95,-16.3),pad('C19',0)])
# South-east: F1 to a via, F bottom bus to SRAM bottom pins 0..3.
x,y=fpga('S',35);T([(x,y),(x,-13.75),(2.75,-13.75)]);V(2.75,-13.75)
for j,i in enumerate(range(31,35)):
    x,y=fpga('S',i);yj=-18.2+.5*j;k=3-j;hx=sram('B',k)[0];d=1.0
    T([(x,y),(x,yj+d),(x+d,yj),(hx-(-15.0-yj),yj),(hx,-15.0),sram('B',k)])

# ==== West: headers J2 and J3 to the west pins ====
# The lowest pin turns down first (leftmost) and so runs lowest into the FPGA.
for p,xv,yh in [(0,-39.3,-9.5),(1,-38.8,-9.0),(2,-38.3,-8.5)]:
    hx,hy=hdr('J2',p);i=round((FY+8.75-yh)/.5);x,y=fpga('W',i);d=1.8
    T([(hx,hy),(-43.2,hy),(xv,hy-(xv+43.2)),(xv,yh+d),(xv+d,yh),(x,y)])
for p,i in ((3,33),(2,34),(1,35)):
    hx,hy=hdr('J3',p);x,y=fpga('W',i)
    T([(hx,hy),(-43.2,hy),(-43.2+abs(y-hy),y),(x,y)])
# VCC: J2 pin 4 to the Y junction, down the decoupling caps, up and along the north row.
hx,hy=hdr('J2',3)
T([(hx,hy),(-43.2,10.1),(-37.2,10.1),(-33.9,6.8),(-33.9,2.42+.0)],POWER)
T([(-33.9,6.8),(-30.0,10.7),(-16.2,10.7)],POWER)
T([(-33.9,2.42),(-33.9,-3.55),(-33.6,-3.55)],POWER);T([(-33.9,-3.55),(-33.9,-5.0),(-33.3,-5.0)],POWER);V(-33.3,-5.0)
T([(-33.3,-5.0),(-33.9,-5.6),(-33.9,-6.6)],POWER)
for cap,i in (('C8',8),('C3',20),('C10',26)):
    x,y=fpga('W',i);T(jog(pad(cap,1),(x,y)))
# North row caps C7, C6, C5: bottom pads on the VCC run, stubs into their north pins.
for cap in ('C7','C6','C5'):
    bx,by=pad(cap,0);i=round((bx-fpga('N',0)[0])/.5);x,y=fpga('N',i);T([(bx,by),(bx,10.7)]);T([(bx,10.7),(x,y)])
    tx,ty=pad(cap,1);T([(tx,ty),(tx,14.0)])
T([(-23.6,14.0),(-16.75,14.0)],POWER);T([U3_PINS[1],(U3_PINS[1][0],14.0)],POWER)

# ==== North: USB power, regulator, LEDs, switches ====
T([(USB[0]+.8,16.6),(USB[0]+.8,15.3),(-22.15,15.3),U3_PINS[0]],POWER)
for x,y in ((-32.3,17.1),pad('C1',0),pad('R1',0)):T([(x,y),(x,15.3)],POWER)
T([U3_PINS[2],(-17.45,15.4),(5.9,15.4),(6.7,16.2),pad('R3',0)],POWER)
T([pad('C2',0),(-13.4,15.4)],POWER);T([pad('R2',0),(-7.25,15.4)])
V(-13.81,20.93);T([pad('D1',0),(-13.81,20.93)])
T([pad('D1',1),(-9.6,21.05),(-9.6,19.1),(-8.0,17.5),pad('R2',1)])
V(-8.18,20.88);T([(S1[0]-4.0,S1[1]),(-8.18,20.88)])
T([(S1[0]+4.0,S1[1]),(.8,19.0),(pad('D3',0)[0],17.45)])
T([pad('D3',1),(3.3,17.45),(3.3,19.5),(4.52,19.51)]);V(4.52,19.51)
T([(4.52,19.51),(pad('D2',0)[0],20.5),pad('D2',0)])
T([pad('D2',1),(6.7,20.4),pad('R3',1)])
T([pad('R4',1),(17.9,15.9),pad('C4',0)])
T([pad('R4',0),(12.9,15.9),(12.17,15.2),(12.17,14.23)]);V(12.17,14.23)
T([(S2[0]-4.0,S2[1]),(9.2,21.2),(9.2,18.2),(8.45,17.45),pad('R3',0)])
V(-9.94,14.6);V(2.81,14.66);T([(-9.94,14.6),(2.81,14.6)])
T([(-9.94,14.6),(-10.6,13.95),(-10.6,13.45)])  # joins the north-east group's outer run

# ==== South: bottom-left header, caps and the clock ====
for j,i in enumerate(range(2,7)):
    x,y=fpga('S',i);yj=-19.0-.5*j;hx,hy=hdr('JB',j);v=-14.6-.207*j;xd=x-(v-yj)
    if hx+(yj+22.4)<xd:T([(x,y),(x,v),(xd,yj),(hx+(yj+22.4),yj),(hx,-22.4),(hx,hy)])
    else:T([(x,y),(x,v),(hx,v-(x-hx)),(hx,hy)])
for cap,i in (('C11',8),('C12',16),('C13',26)):
    x,y=fpga('S',i);T(jog((x,y),pad(cap,1),'v'))
V(-22.3,-18.6);T([pad('C11',0),(-23.5,-18.45),(-22.3,-18.6)]);T([pad('C12',0),(-20.6,-17.6),(-21.6,-18.6),(-22.3,-18.6)])
V(-13.15,-18.2);T([pad('C13',0),(-14.3,-17.2),(-13.15,-18.2)])
T([pad('C14',1),(-17.0,-22.9),(-16.5,-22.38),u4('L',3)])
V(-19.4,-18.3);T([u4('L',0),(-16.3,-20.43),(-18.4,-18.3),(-19.4,-18.3)])
V(-8.53,-19.04);T([u4('R',0),(-9.9,-20.425),(-8.53,-19.04)]);T([(-8.53,-19.04),(-8.07,-19.5),(-3.3,-19.5),pad('R6',0)])
T([u4('R',1),(-8.9,-21.075),(-7.675,-22.3),X1[0]])
T([X1[2],(.05,-21.35),pad('R5',0)])
T([pad('R6',1),(1.15,-19.4),pad('R5',1)])

# ==== Stitching vias: those read from the photo, and the regular grid on the right ====
for x,y in [(2.88,22.97),(-5.2,17.39),(25.53,17.41),(18.12,11.89),(25.55,11.84),(-1.77,11.36),(8.58,11.32),
            (-8.52,10.13),(-7.44,9.98),(-6.58,8.66),(-38.55,13.0),(-33.34,12.72),(-27.54,12.74),(-33.28,8.39),
            (12.33,3.96),(-37.16,4.17),(2.61,2.68),(25.58,1.13),(-35.12,.08),(-41.2,-.69),(2.63,-4.44),
            (-4.41,-8.78),(2.47,-12.17),(-38.45,-13.48),(-9.21,-13.96),(-34.13,-15.01),(20.03,-15.03),(-38.31,-17.54),
            (3.34,-18.99),(10.98,-19.77),(2.85,-22.95),(10.98,-22.95),(4.0,-11.9)]:V(x,y)
for x in (25.5,33.0,40.3):
    for y in (23.0,17.5,12.0,6.75,1.25,-4.5,-10.0,-15.0,-19.5):
        if (25<x<41 and 18<y<23.5) or (x<26 and -14.5<y<0) :continue
        if not any(abs(x-vx)<1 and abs(y-vy)<1 for vx,vy,_ in vias):V(x,y,.22)

# Silkscreen, placed as in the photo: (text, centre x, y, cap height mm, rotation, width mm).
LABELS=[('COR24-TB',33.2,20.1,2.9,0,14.5),('makerlisp.com',-35.15,-20.0,1.75,0,14.9),
 ('U3',-15.75,23.25),('D1',-11.15,22.65),('S1',-7.5,23.25),('D2',5.5,22.65),('S2',9.15,23.25),('R1',-25.5,22.1),
 ('R2',-8.0,19.25),('D3',2.75,19.25),('R3',9.1,17.5),('R4',15.15,17.5),('C4',20.25,17.5),('C7',-26.0,12.6),
 ('U1',-32.65,9.85),('C8',-35.35,4.25),('C17',.5,2.7),('C18',14.5,4.1),('C3',-35.35,-1.75),('J3',-43.25,-1.75),
 ('C10',-35.6,-5.0),('C16',.5,-3.3),('U2',28.0,-7.55),('C15',.5,-12.0),('C13',-17.1,-16.4),('C11',-25.75,-18.6,1.1,90),
 ('C12',-21.85,-18.6,1.1,90),('05',-19.1,12.1),('U3',-19.1,13.6),('R2',-10.35,17.5),('C19',20.5,-16.85),('L14',-15.75,-18.9),('C14',-19.25,-20.4),('R6',-4.75,-19.35),
 ('R5',3.75,-21.1),('X1',1.4,-22.9),('J5',24.65,-22.9)]

def font(mm):
    for f in FONTS:
        if Path(f).exists():return ImageFont.truetype(f,max(1,round(mm*PX*SS)))
    raise SystemExit('no font for the COR24 labels: install FreeSans or use macOS Arial')

def render(path=OUT/'cor24-top-artwork.png'):
    s=PX*SS;W,H=round(PW*PX),round(PH*PX)
    im=Image.new('RGB',(W*SS,H*SS),POUR);d=ImageDraw.Draw(im)
    P=lambda x,y:((x+PW/2)*s,(PH/2-y)*s)
    def line(pts,w,col):
        q=[P(*p) for p in pts];r=w*s/2
        if len(q)>1:d.line(q,fill=col,width=max(1,round(w*s)),joint='curve')
        for x,y in q:d.ellipse((x-r,y-r,x+r,y+r),fill=col)
    def box(x,y,w,h,col):a=P(x-w/2,y+h/2);b=P(x+w/2,y-h/2);d.rectangle((a,b),fill=col)
    def disc(x,y,r,col):cx,cy=P(x,y);d.ellipse((cx-r*s,cy-r*s,cx+r*s,cy+r*s),fill=col)
    for x0,y0,x1,y1 in bare:d.rectangle((P(x0,y1),P(x1,y0)),fill=GAP)
    for pts,w in traces:line(pts,w+2*CLEAR,GAP)
    for kind,x,y,a,b in pads:
        if kind=='rect':box(x,y,a+2*CLEAR,b+2*CLEAR,GAP)
        else:disc(x,y,a+CLEAR,GAP)
    for x,y,r in vias:disc(x,y,r+CLEAR,GAP)
    for pts,w in traces:line(pts,w,POUR)
    for kind,x,y,a,b in pads:
        if kind=='rect':box(x,y,a,b,TIN)
        else:disc(x,y,a,TIN);disc(x,y,b,HOLE)
    for x,y,r in vias:
        if r>.25:disc(x,y,r,TIN)
        else:disc(x,y,r,tuple(int(c*.8) for c in POUR))
        disc(x,y,r*.45,HOLE)
    for lab in LABELS:
        text,x,y=lab[:3];size,rot,width=(list(lab[3:])+[1.1,0,None][len(lab)-3:])[:3]
        f=font(size*1.39);l,t_,r,b=f.getbbox(text,anchor='ls')
        t=Image.new('L',(r-l+8,b-t_+8),0);ImageDraw.Draw(t).text((4-l,4-t_),text,font=f,fill=255,anchor='ls')
        # The board's face is narrower than Arial: part labels at 88 % width.
        t=t.resize((round(width*s*(t.width/(r-l))) if width else round(t.width*.88),t.height),Image.LANCZOS)
        if rot:t=t.rotate(rot,expand=True)
        # Centre on the capital-height box, so descenders do not shift the label.
        cx,cy=P(x,y);cap=-f.getbbox('H',anchor='ls')[1]
        top=cy-t.height/2 if rot else cy-(4-t_-cap/2)
        im.paste(Image.new('RGB',t.size,SILK),(round(cx-t.width/2),round(top)),t)
    # J5 outline bracket (photo).
    for pts in ([(26.9,-21.6),(43.6,-21.6)],[(26.9,-21.6),(26.9,-24.3)]):line(pts,.2,SILK)
    # A 48-colour palette keeps the anti-aliased edges and a quarter of the bytes.
    im=im.resize((W,H),Image.LANCZOS).quantize(48,method=Image.Quantize.MEDIANCUT);im.save(path,optimize=True);return im

if __name__=='__main__':
    render()
    print('COR24 artwork: %d traces, %d pads, %d vias'%(len(traces),len(pads),len(vias)))
