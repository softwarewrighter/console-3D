"""Additional photo-led procedural equipment. Geometry in meters, Z up, front -Y.
Uses low-level helpers from console_scene and pcdual_scene; no source mesh parts.
"""
from mathutils import Matrix
EQ_ROOT=None

def eq_group(name):
    g=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(g);g.parent=EQ_ROOT;return g

def eq_own(g,start):pc_own(g,start)

def eq_key(name,loc,w,d,material,angle=0,height=None):
    rot=Matrix.Rotation(angle,4,'X');center=Vector(loc);height=(.009 if w>.006 else .0008) if height is None else height
    verts=[]
    for ww,dd,z in [(w,d,0),(w*.94,d*.92,height*.78),(w*.83,d*.80,height)]:
        verts += [center+rot@Vector((u*ww/2,v*dd/2,z)) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    verts.append(center+rot@Vector((0,0,height*.88)))
    faces=[(3,2,1,0)]+[(r*4+i,r*4+(i+1)%4,(r+1)*4+(i+1)%4,(r+1)*4+i) for r in range(2) for i in range(4)]+[(8+i,8+(i+1)%4,12) for i in range(4)]
    o=mesh(name,verts,faces,material);o['keycap']=True;return o

def build_3279():
    global EQ_ROOT
    EQ_ROOT=bpy.data.objects['IBM 3279 graphics workstation']
    beige=mat('3279 textured warm beige',(.53,.50,.43),.04,.58);dark=mat('3279 charcoal bezel',(.010,.012,.014),.03,.5)
    keywhite=mat('3279 ivory keys',(.74,.72,.64),0,.43);keyblack=mat('3279 dark keys',(.014,.017,.019),.02,.4)
    # Blank screen (spot feedback 2026-12-22, user decision): dark, slightly
    # glossy, non-emissive glass. The CRT mesh, its name, its material name and
    # its UVs are kept so a viewer can texture the screen at run time.
    glass=mat('3279 graphics screen',(.016,.020,.022),0,.16);glass.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.35
    badge=print_material('3279 IBM badge','3279-badge.png')
    # Spot feedback 2026-12-22 (notes 114539, 114719, 115149): the front is
    # wider and lower than before, 1.43:1 as measured on the frontal rcsri
    # photo, and the monitor sits low on a short base set back under it.
    # W x H is the dark front; top is its upper edge; controls are placed from
    # the bezel edges as measured on that photo.
    W,H,zc=.528,.370,.262;top=zc+H/2;sz=zc-.006
    g=eq_group('3279 display cabinet');start=len(PARTS)
    sections=[(-.040,W+.004,H+.004,zc,.022),(-.012,W+.006,H+.006,zc,.025),(.255,W-.008,H-.010,zc-.003,.042),(.420,W-.048,H-.055,zc-.013,.046)];n=24
    verts=[v for y,w,h,z,r in sections for v in pc_round_ring(w,h,y,z,r)]
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)]+[tuple(range(72,96))]
    o=mesh('3279 deep rounded beige cabinet',verts,faces,beige)
    for f in o.data.polygons:f.use_smooth=True
    outer=pc_round_ring(W,H,-.046,zc,.022);inner=pc_round_ring(.365,.258,-.047,sz,.020)
    mesh('3279 dark front surround',outer+inner,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],dark)
    back=pc_round_ring(.334,.248,-.023,sz,.018)
    o=mesh('3279 sculpted inner bezel',inner+back,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],dark)
    for f in o.data.polygons:f.use_smooth=True
    # Note 143020 (finnegan): a thin light line ran round the screen's edge in
    # the web viewer. The flat-edged CRT stopped 1 mm short of the bezel's back
    # ring, and the viewer's room light lit the cabinet's inside through the
    # gap. A dark backing just behind the ring closes the tunnel.
    o=mesh('3279 dark screen backing',pc_round_ring(.350,.262,-.0226,sz,.022),[tuple(range(n))],dark)
    verts=[];uv=[];nx=28;nz=24
    for j in range(nz+1):
        v=j/nz
        for i in range(nx+1):
            u=i/nx;x=(u-.5)*.332;z=(v-.5)*.246
            verts.append((x,-.024-.007*(1-(2*u-1)**2)*(1-(2*v-1)**2),sz+z));uv.append((u,v))
    o=mesh('3279 convex color CRT',verts,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)],glass);layer=o.data.uv_layers.new()
    for loop in o.data.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    for f in o.data.polygons:f.use_smooth=True
    pc_plate('3279 IBM bezel badge',(0,-.048,top-.037),.029,.019,badge)
    # Lower ID plate under the screen (model / serial labels in the photos).
    box('3279 lower ID plate recess',(0,-.048,top-.344),(.032,.004,.026),keyblack,.001)
    idgray=mat('3279 ID label',(.20,.20,.19),0,.5)
    for i,z in enumerate((top-.337,top-.345,top-.353)):box('3279 lower ID label',(0,-.0505,z),(.026 if i!=1 else .020,.001,.0055),WHITE if i==1 else idgray,0)
    # Note 115245: status lamps upper left, in a small dark recess; two lit
    # red in the finnegan photo, the third (below them) unlit.
    lit=mat('3279 lit red status lamp',(.85,.05,.03),0,.3);p=lit.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(1,.08,.04,1);p.inputs['Emission Strength'].default_value=6
    unlit=mat('3279 unlit status lamp',(.10,.012,.010),0,.35)
    box('3279 status lamp recess',(-W/2+.034,-.049,top-.083),(.021,.004,.044),keyblack,.002)
    for i in range(3):cyl('3279 status lamp',(-W/2+.032,-.052,top-.071-i*.012),.0022,.003,lit if i<2 else unlit,(0,-1,0),16)
    box('3279 red power rocker bezel',(-W/2+.043,-.049,top-.288),(.023,.005,.056),keyblack,.003)
    box('3279 red power rocker',(-W/2+.043,-.053,top-.288),(.015,.006,.038),RED,.002)
    text('3279 power I','I',(-W/2+.043,-.057,top-.277),.010,WHITE);text('3279 power O','O',(-W/2+.043,-.057,top-.300),.009,WHITE)
    box('3279 upper right control recess',(W/2-.041,-.049,top-.117),(.026,.004,.107),keyblack,.003)
    for i in range(3):
        box('3279 blue control button',(W/2-.041,-.052,top-.084-i*.033),(.015,.005,.013),BLUE,.001)
        cyl('3279 control indicator',(W/2-.041,-.055,top-.099-i*.033),.0017,.001,WHITE,(0,-1,0),12)
    # Two separate round knobs on the bezel (no recess), as both photos show.
    # Their faces carry the printed symbols (note 143125 and the empty note
    # beside it, rcsri): upper audible alarm volume (bell), lower brightness
    # (sun), as IBM's 3279 bezel has them; textures/3279-knob-*.png, turned as
    # the knobs stood in the rcsri photo.
    for z,face,name in ((top-.263,'alarm','3279 alarm volume knob'),(top-.314,'brightness','3279 brightness knob')):
        cyl(name,(W/2-.047,-.051,z),.009,.006,keyblack,(0,-1,0),24)
        r=.0083;ring=[(W/2-.047+r*math.cos(2*math.pi*i/32),-.0542,z+r*math.sin(2*math.pi*i/32)) for i in range(32)]
        o=mesh(name+' face',ring+[(W/2-.047,-.0542,z)],[(i,(i+1)%32,32) for i in range(32)],print_material('3279 '+face+' knob face','3279-knob-'+face+'.png'))
        layer=o.data.uv_layers.new()
        for loop in o.data.loops:
            i=loop.vertex_index;layer.data[loop.index].uv=(.5,.5) if i==32 else (.5+.5*math.cos(2*math.pi*i/32),.5+.5*math.sin(2*math.pi*i/32))
    # The side slits and seam lie flush on the tapering side (feedback 2026-12-22),
    # in the flat band below the rounded top edge.
    def side_at(y):
        for (y0,w0,h0,z0,r0),(y1,w1,h1,z1,r1) in zip(sections,sections[1:]):
            if y<=y1 or y1==sections[-1][0]:
                t=max(0,min(1,(y-y0)/(y1-y0)));return [a+(b-a)*t for a,b in ((w0,w1),(h0,h1),(z0,z1),(r0,r1))]
    for side in (-1,1):
        for i in range(25):
            y=.16+i*.0075;w,h,z,r=side_at(y)
            box('3279 side cooling slit',(side*(w/2-.0004),y,z+h/2-r-.0225),(.0015,.0023,.043),dark,.0005)
        pc_cable('3279 side panel seam',[(side*(side_at(y)[0]/2-.0002),y,z) for y,z in ((.005,zc-.076),(.255,zc-.040),(.402,zc-.027),(.402,zc+.098))],.00065,dark)
    eq_own(g,start)
    # Note 115149: a short base set back under the housing, which overhangs
    # it at the front; no front vent (neither photo shows one).
    g=eq_group('3279 pedestal');start=len(PARTS);base=zc-H/2
    box('3279 stand plinth',(0,.15,.018),(.340,.270,.036),beige,.008)
    box('3279 tilt neck',(0,.15,(.030+base)/2+.003),(.200,.150,base-.030+.006),beige,.010)
    cyl('3279 tilt pivot',(.101,.12,(.036+base)/2),.008,.005,CHROME,(1,0,0),24);eq_own(g,start)
    g_kb=eq_group('3279 sculpted keyboard');start=len(PARTS);cy=-.330
    # Notes 114958, 115043: a bulky case, a tall vertical front lip and end
    # walls with broad rounded edges, and a raised flat rear section behind
    # the key wells; the key plane slopes up from the front lip to it.
    angle=math.radians(12);front,rear=.046,cy+.092
    def kz(y):return front-.002+(y-(cy-.13))*math.tan(angle)
    ridge=front+(rear-(cy-.13))*math.tan(angle)
    profile('3279 keyboard body',-.290,.290,[(cy-.13,.004),(cy+.13,.004),(cy+.13,ridge+.002),(rear+.012,ridge+.006),(rear,ridge),(cy-.13,front)],beige,.012)
    # Spot-the-differences feedback 2026-12-20: each key cluster sits in its own
    # dark well in the light case, with raised case-colored ribs between the
    # wells. Layout read from the finnegan photo (feedback 2026-12-22), left
    # to right: 2x4 program function keys | 15-unit staggered typewriter block,
    # dark modifier keys at its ends and a dark space row | 2x4 cursor keys |
    # 3x4 command keys, last column red, green, blue, ivory. Wide right margin.
    u=.0205;g=.0123;pitch=.022;rows=[cy+.066-r*pitch for r in range(4)];space=rows[3]-pitch
    def well(name,x0,x1,y0,y1):
        o=box(name,((x0+x1)/2,(y0+y1)/2,kz((y0+y1)/2)+.001),(x1-x0,y1-y0,.005),keyblack,.002);o.rotation_euler.x=angle
    def rib(x,y0,y1):
        o=box('3279 case rib between key wells',(x,(y0+y1)/2,kz((y0+y1)/2)+.004),(.006,y1-y0,.011),beige,.002);o.rotation_euler.x=angle
    top,bottom=rows[0]+pitch/2+.002,rows[3]-pitch/2-.002;low=space-pitch/2-.002
    lx=-.257;mx=lx+2*u+g;nx=mx+15*u+g;cx=nx+2*u+g
    well('3279 program function key well',lx-.002,lx+2*u+.002,bottom,top)
    well('3279 main key well',mx-.002,mx+15*u+.002,low,top)
    well('3279 cursor key well',nx-.002,nx+2*u+.002,bottom,top)
    well('3279 command key well',cx-.002,cx+3*u+.002,bottom,top)
    ribs=[mx-g/2,nx-g/2,cx-g/2]
    for x in ribs:rib(x,low-.003,top+.003)
    def key(name,x0,units,y,material):eq_key(name,(x0+units*u/2,y,kz(y)+.003),units*u-.0022,pitch-.002,material,angle)
    W1,K='w','k'
    layout=[[(1,W1)]*13+[(2,K)],[(1.5,K)]+[(1,W1)]*12+[(1.5,K)],[(1.75,K)]+[(1,W1)]*11+[(2.25,K)],[(1.25,K)]+[(1,W1)]*11+[(2.75,K)]]
    for y,row in zip(rows,layout):
        x=mx
        for units,c in row:key('3279 alphanumeric key',x,units,y,keywhite if c==W1 else keyblack);x+=units*u
        for c in range(2):
            key('3279 left command key',lx+c*u,1,y,keyblack);key('3279 cursor key',nx+c*u,1,y,keyblack)
    accents=[RED,mat('3279 green command key',(.08,.32,.15)),BLUE,keywhite]
    for row,y in enumerate(rows):
        for col in range(3):key('3279 right command key',cx+col*u,1,y,accents[row] if col==2 else keyblack)
    x=mx
    for units in (1.5,1,8.5,1.5,2.5):
        key('3279 black space bar' if units==8.5 else '3279 black space row key',x,units,space,keyblack);x+=units*u
    # The palm rest is three panels: seams at both ends of the main key well.
    for x in ribs[:2]:
        pc_cable('3279 keyboard wrist seam',[(x,cy-.1305,.006),(x,cy-.1305,front-.004),(x,cy-.125,front+.0005),(x,low-.004,kz(low-.004)+.0005)],.00055,keyblack)
    eq_own(g_kb,start)
    g=eq_group('3279 keyboard lead');start=len(PARTS);pc_cable('3279 black keyboard lead',[(0,cy+.13,.045),(0,-.15,.024),(-.04,-.10,.024),(-.04,.02,.04)],.0035,keyblack);eq_own(g,start)

# IBM 029 builder lives in keypunch_scene.py, composed by make-ibm029.xtl.

def build_cor24():
    global EQ_ROOT
    EQ_ROOT=bpy.data.objects['COR24 TB development board']
    mask=mat('COR24 green solder mask',(.045,.18,.12),.15,.47);edgegreen=mat('COR24 laminate edge',(.15,.22,.11),0,.7);black=mat('COR24 black packages',(.010,.014,.017),.05,.48);tin=mat('COR24 solder and tin',(.49,.51,.48),.80,.27);gold=mat('COR24 gold header pins',(.50,.36,.09),.75,.29);ceramic=mat('COR24 tan capacitors',(.32,.24,.13),0,.5)
    g=eq_group('COR24 board laminate and artwork');start=len(PARTS)
    box('COR24 90 x 50 mm laminate',(0,0,.0008),(.090,.050,.0016),edgegreen,.0018)
    o=pc_plate('COR24 solder mask and routing',(0,0,.00162),.089,.049,print_material('COR24 reconstructed trace artwork','cor24-top-artwork.png'),0)
    eq_own(g,start)
    # Spot feedback 2026-12-28 (note 145303): the board artwork's traces run
    # between these parts' pads (scripts/make_cor24_artwork.py, same board
    # millimetres). Part centres were read from the top photo rectified to the
    # board plane; the artwork and this builder must move together.
    g=eq_group('COR24 FPGA and SRAM');start=len(PARTS)
    fx,fy=-.0198,-.00225
    box('Lattice FPGA LQFP body',(fx,fy,.0029),(.020,.020,.0024),black,.00025)
    # The marking reads bottom to top on the real chip (feedback 2026-12-20):
    # the label is turned a quarter turn, LATTICE's L at the bottom.
    turn=Matrix.Rotation(math.pi/2,4,'Z');loc=Vector((fx,fy,.00415))
    decal('Lattice FPGA markings',[loc+turn@Vector((x,y,0)) for x,y in [(-.0095,-.0095),(.0095,-.0095),(.0095,.0095),(-.0095,.0095)]],print_material('COR24 FPGA marking','cor24-fpga-label.png'))
    cyl('FPGA pin one index',(fx-.008,fy-.008,.0042),.00065,.00008,black,(0,0,1),12)
    # The two larger round mold marks, top left and bottom right, as in the photo.
    for x,y in ((-.0072,.0072),(.0072,-.0072)):cyl('FPGA mold mark',(fx+x,fy+y,.00412),.0012,.00006,mat('COR24 FPGA mold mark',(.006,.009,.012),.05,.30),(0,0,1),20)
    for side in (-1,1):
        for i in range(36):
            p=-.00875+i*.0005
            for x,y,sx,sy in [(fx+side*.0107,fy+p,.0015,.00022),(fx+p,fy+side*.0107,.00022,.0015)]:
                box('FPGA gull wing lead',(x,y,.00215),(sx,sy,.00032),tin,0)
    # TSOP-II 44: 22 leads a side at 0.8 mm (0.83 on this board's 90 mm frame).
    sx,sy=.0164,-.0077
    box('ISSI SRAM TSOP body',(sx,sy,.0028),(.0188,.0109,.002),black,.00020)
    pc_plate('ISSI SRAM markings',(sx,sy,.00385),.0180,.0102,print_material('COR24 SRAM marking','cor24-sram-label.png'),0)
    for side in (-1,1):
        for i in range(22):box('SRAM gull wing lead',(sx+(i-10.5)*.00083,sy+side*.00575,.00205),(.00032,.0012,.00030),tin,0)
    eq_own(g,start)
    g=eq_group('COR24 USB power and switches');start=len(PARTS)
    # Mini USB shell, with an actual hollow front mouth.
    # The connector overhangs the top edge by about 2 mm, as in the photo.
    x=-.038;y=.0215
    box('mini USB top shell',(x,y,.0060),(.0078,.0105,.00045),CHROME,.00025)
    for side in (-1,1):box('mini USB side shell',(x+side*.0038,y,.0040),(.00045,.0105,.0040),CHROME,.00012)
    box('mini USB black tongue',(x,y+.002,.0038),(.0053,.004,.0010),black,.0001)
    for i in range(5):box('mini USB contact',(x-.0016+i*.0008,y+.0025,.0044),(.0004,.003,.00018),gold,0)
    # SOT-223 regulator: three terminals at 2.35 mm below, the wide tab above.
    box('voltage regulator U3',(-.0197,.0186,.0025),(.0065,.0035,.0016),black,.0002)
    box('regulator tab',(-.0197,.0217,.0019),(.0032,.0026,.0003),tin,0)
    for i in range(3):box('regulator terminal',(-.02205+i*.00235,.0160,.0019),(.0008,.0020,.0003),tin,0)
    # Between the USB and the regulator: a dark capacitor, C1 and R1.
    box('dark tantalum capacitor by USB',(-.0323,.0204,.0027),(.0029,.0070,.0022),black,.0003)
    for side in (-1,1):box('tantalum capacitor terminal',(-.0323,.0204+side*.0033,.0019),(.0024,.0010,.0006),tin,0)
    # Tact switches S1 and S2 with their SMD leads on the pads either side.
    for x in (-.0032,.01415):
        box('pushbutton metal cage',(x,.0212,.0028),(.0056,.0036,.002),CHROME,.0003)
        box('pushbutton dark red plunger',(x,.0212,.0041),(.0035,.0019,.0009),RED,.0003)
        for side in (-1,1):box('pushbutton lead',(x+side*.0037,.0212,.0019),(.0018,.0009,.0003),tin,0)
    eq_own(g,start)
    g=eq_group('COR24 passive components');start=len(PARTS)
    # Name: centre (mm), pad axis ('h' left-right, 'v' below-above), pad spacing (mm).
    led=mat('COR24 LED lens',(.62,.60,.50),0,.25)
    parts={'C1':(-29.0,18.5,'v',2.4),'R1':(-25.8,18.0,'v',1.7),'C2':(-13.4,17.0,'v',2.6),
        'D1':(-11.6,21.05,'h',1.9),'R2':(-7.25,16.8,'v',1.7),'D3':(1.5,17.45,'h',1.7),'D2':(5.3,21.0,'h',1.7),
        'R3':(6.7,18.3,'v',1.7),'R4':(14.9,15.9,'h',1.9),'C4':(20.15,15.85,'h',1.7),
        'C7':(-23.6,12.1,'v',2.0),'C6':(-20.9,12.1,'v',2.0),'C5':(-16.75,12.1,'v',2.0),
        'C8':(-34.75,2.42,'h',1.6),'C3':(-34.45,-3.55,'h',1.6),'C10':(-34.7,-6.6,'h',1.6),
        'C17':(-3.3,2.73,'h',1.6),'C16':(-3.4,-3.24,'h',1.6),'C15':(-3.45,-12.15,'h',1.6),
        'C18':(15.75,2.4,'h',1.6),'C19':(16.75,-17.0,'h',1.6),
        'C11':(-24.4,-17.6,'v',1.7),'C12':(-20.6,-16.0,'v',1.9),'C13':(-15.35,-16.1,'v',1.9),
        'C14':(-21.0,-22.9,'h',1.6),'R6':(-1.8,-19.4,'h',1.7),'R5':(1.4,-20.5,'v',1.7)}
    for name,(x,y,axis,span) in parts.items():
        x,y,span=x/1000,y/1000,span/1000;along=(1,0) if axis=='h' else (0,1)
        wide=.0013 if name in ('C1','C2') else .00095;length=span*.62
        def sz(a,b):return (a,b) if axis=='h' else (b,a)
        for side in (-1,1):box(name+' solder pad',(x+side*span/2*along[0],y+side*span/2*along[1],.00182),(*sz(.00065,wide+.0001),.00025),tin,0)
        kind={'C':'capacitor','R':'resistor','D':'LED'}[name[0]]
        box(name+' SMD '+kind,(x,y,.00208),(*sz(length,wide),.0006),{'C':ceramic,'R':black,'D':led}[name[0]],.00005)
    # L14 / U4: TSSOP-8, four leads on each short side.
    box('U4 TSSOP package',(-.0126,-.0214,.0023),(.0044,.0032,.0011),black,.0001)
    for side in (-1,1):
        for i in range(4):box('U4 gull wing lead',(-.0126+side*.00245,-.0214+.000975-.00065*i,.00195),(.0009,.00030,.0003),tin,0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=(-.00415,-.0223,.0031));o=bpy.context.object;o.name='blue resonator X1';o.scale=(.0029,.0020,.0018);register(o,BLUE)
    eq_own(g,start)
    # Spot-the-differences feedback 2026-12-20, applied to all four headers:
    # these are straight through-hole headers, pins perpendicular to the board
    # (in the near-overhead photo they lean outward from its center only by
    # perspective). Not angled: an earlier model turned them outward above the
    # body, and a second guess laid them flat. Plastic body on the board, pins
    # about 6 mm above it and through the board. Positions measured on the
    # photo: J2 and J3 sit lower with a wider gap, the bottom-left header is at
    # the corner.
    g=eq_group('COR24 straight pin headers');start=len(PARTS)
    for name,x,y,n,axis in [('J2 left upper',-.044,.0027,4,'y'),('J3 left lower',-.044,-.0175,6,'y'),('bottom left',-.0415,-.0232,6,'x'),('J5 bottom right',.0278,-.0232,6,'x')]:
        for i in range(n):
            xx=x+(i*.00254 if axis=='x' else 0);yy=y+(i*.00254 if axis=='y' else 0)
            box(name+' plastic header',(xx,yy,.0016+.00127),(.0025,.0025,.00254),black,.00015)
            box(name+' straight pin',(xx,yy,.0036),(.00064,.00064,.0130),gold,0)
    eq_own(g,start)

def build_macbook():
    global EQ_ROOT
    EQ_ROOT=bpy.data.objects['MacBook Pro M1 Max']
    alloy=mat('MacBook satin aluminum',(.42,.45,.47),.80,.30);black=mat('MacBook black keys bezel',(.006,.008,.010),.05,.40);seam=mat('MacBook seams',(.06,.07,.08),.2,.45)
    g=eq_group('MacBook base');start=len(PARTS)
    box('MacBook rounded lower unibody',(0,0,.009),(.356,.248,.0168),alloy,.006)
    box('MacBook keyboard inset',(0,.031,.0175),(.281,.115,.0012),black,.003)
    for row in range(6):
        y=.079-row*.0172
        for col in range(14 if row<5 else 5):
            if row==5:
                x=[-.119,-.097,0,.097,.119][col];w=.155 if col==2 else .019
            else:x=-.127+col*.0195;w=.0182
            eq_key('MacBook key',(x,y,.0178),w,.0143,black,height=.0009)
    for side in (-1,1):
        pc_plate('MacBook speaker perforations',(side*.158,.034,.0177),.018,.123,print_material('MacBook perforated speaker grille','macbook-speakers.png'),0)
        for y in (-.02,.028,.067):box('MacBook USB C port',(side*.1782,y,.009),(.0006,.009,.003),black,.001)
    # A trackpad seam is a shallow outline rather than a raised block.
    for x in (-.0775,.0775):box('MacBook trackpad side seam',(x,-.062,.01755),(.00025,.088,.00012),seam,0)
    for y in (-.106,-.018):box('MacBook trackpad end seam',(0,y,.01755),(.155,.00025,.00012),seam,0)
    box('MacBook front opening relief',(0,-.124,.012),(.060,.0014,.004),seam,.001)
    for x in (-.14,.14):
        for y in (-.09,.09):cyl('MacBook rubber foot',(x,y,.001),.007,.002,RUBBER,(0,0,1),24)
    cyl('MacBook hinge barrel',(0,.118,.019),.004,.285,black,(1,0,0),32);eq_own(g,start)
    g=eq_group('MacBook open display');start=len(PARTS)
    box('MacBook thin rounded display shell',(0,0,.115),(.354,.005,.230),alloy,.003)
    pc_plate('MacBook black screen surround',(0,-.0028,.115),.348,.224,black)
    # Blank screen (spot feedback 2026-12-22, user decision): dark, slightly
    # glossy, non-emissive glass. The plate, its UVs and its material name (the
    # merged node's name) are kept so a viewer can texture it at run time.
    screen=mat('MacBook APL wallpaper',(.012,.013,.015),0,.14);screen.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.35
    pc_plate('MacBook APL display',(0,-.0030,.119),.331,.205,screen)
    box('MacBook camera notch',(0,-.0033,.217),(.025,.0004,.008),black,.001)
    cyl('MacBook camera lens',(0,-.0037,.218),.0013,.0002,seam,(0,-1,0),16)
    eq_own(g,start);g.location=(0,.119,.019);g.rotation_euler.x=math.radians(-12)
