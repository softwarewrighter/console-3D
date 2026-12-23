"""TRS-80 Model I: separate component frames, reference-led exterior surfaces.

Meters, Blender Z up, front -Y. See docs/trs80.md for evidence and uncertainties.
Appended after console_scene.py by make-trs80.xtl, not an independent bpy entry.
"""
from mathutils import Matrix


def trs_group(name):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o)
    o.parent=bpy.data.objects['TRS-80 Model I desktop system']
    return o


def trs_own(group,start):
    for o in PARTS[start:]:
        world=o.matrix_world.copy();o.parent=group;o.matrix_world=world


def trs_plate(name,center,width,height,material,rotation=(math.pi/2,0,0)):
    rot=Matrix.Rotation(rotation[0],4,'X')
    return decal(name,[Vector(center)+rot@Vector((x,y,0)) for x,y in [(-width/2,-height/2),(width/2,-height/2),(width/2,height/2),(-width/2,height/2)]],material)


def trs_cable(name,points,radius,material):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=12
    data.bevel_depth=radius;data.bevel_resolution=2
    spline=data.splines.new('BEZIER');spline.bezier_points.add(len(points)-1)
    for p,co in zip(spline.bezier_points,points):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);register(o,material)
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH')


def trs_key(name,x,y,z,width,legend,atlas,ivory=False):
    # Sloping sides and a shallow dished top, rather than printed cubes.
    depth=.016;h=.010;verts=[]
    for w,d,zz in [(width,depth,0),(width-.002,depth-.002,h*.8),(width-.004,depth-.004,h)]:
        verts.extend([(u*w/2,v*d/2,zz) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    verts.append((0,0,h-.0012));faces=[(3,2,1,0)]
    for ring in range(2):
        faces.extend([(ring*4+i,ring*4+(i+1)%4,(ring+1)*4+(i+1)%4,(ring+1)*4+i) for i in range(4)])
    faces.extend([(8+i,8+(i+1)%4,12) for i in range(4)])
    angle=math.radians(10);rot=Matrix.Rotation(angle,4,'X');center=Vector((x,y,z))
    o=mesh(name,[center+rot@Vector(v) for v in verts],faces,bpy.data.materials['TRS-80 cream keycaps'] if ivory else bpy.data.materials['TRS-80 black keycaps'],.0005);o['keycap']=True
    if legend is None:return
    w=width-.004;d=depth-.004
    o=decal(name+' legend',[center+rot@Vector(v) for v in [(-w/2,-d/2,h+.00015),(w/2,-d/2,h+.00015),(w/2,d/2,h+.00015),(-w/2,d/2,h+.00015)]],atlas)
    layer=o.data.uv_layers.active;col=legend%8;row=legend//8
    for loop in o.data.loops:
        u,v=layer.data[loop.index].uv;layer.data[loop.index].uv=((col+u)/8,1-(row+1-v)/8)


def build_trs80():
    # Warm champagne brushed silver, as in binarysequence, jueden and davejones.
    # Base colours from step 049: photo patches in linear RGB, each photo
    # white-balanced on a neutral area, the render on its gray background.
    # Measured neutral (.534,.537,.492) moved a third of the way in hue toward
    # the unbalanced binarysequence photo, brightness kept (user, step 052).
    silver=mat('TRS-80 silver painted ABS',(.570,.552,.441),.85,.26)
    edge_silver=mat('TRS-80 bright trim',(.57,.59,.60),.7,.25)
    mat('TRS-80 cream keycaps',(.955,.81,.54),0,.45)
    charcoal=mat('TRS-80 textured charcoal',(.018,.021,.022),.07,.52)
    mat('TRS-80 black keycaps',(.012,.014,.016),.03,.36)
    dark=mat('TRS-80 recess interiors',(.004,.006,.007),0,.8)
    screen=mat('unpowered gray CRT phosphor',(.20,.23,.235),.08,.26)
    # Broad glass reflection is part of the photographed blank, powered-off CRT.
    p=screen.node_tree.nodes.get('Principled BSDF');p.inputs['Coat Weight'].default_value=.35;p.inputs['Coat Roughness'].default_value=.2
    badges={key:print_material('TRS-80 '+key+' printed badge','trs80-'+key+'-badge.png') for key in ('cpu','expansion','monitor','disk')}
    atlas=print_material('TRS-80 key legend atlas','trs80-key-legends.png',True)

    # Keyboard/CPU, museum width 424 mm, depth 205 mm, rear height 85 mm.
    group=trs_group('keyboard CPU assembly');start=len(PARTS);cy=-.235
    # Case (notes 20261222-195627, steps 045-053; user's end-profile sketches,
    # binarysequence right end, IMG_7201 and rama IMG_7206 in references/).
    # Seen from the side: a rounded-rectangle body (flat top and bottom, a
    # near-vertical front face, 7 mm corners, the shell seam along it) with a
    # thin triangular wedge on top: it starts on the body top just behind the
    # front corner, rises straight to a sharp peak a 16 mm gray band behind
    # the key well, then drops back onto the body top.
    # The recessed well, with rounded corners, is cut into wedge and body.
    # Layout from the six-photo landmark fit (step 053, rama added): recess
    # f+13.7..f+148.5, 23 mm side margin left and 20 mm right; peak f+165
    # (0.80 of the depth) at z 76; scripts/landmark_fit/trs80/.
    f=cy-.1025;angle=math.radians(10);R=f+.205
    def deck(y):return .036+(y-f)*math.tan(angle)
    wy0,wy1,wl,wr=f+.0137,f+.1485,-.1888,.1922;H=.052;Z0=.002;SZ=.022;RC=.007
    # Rear (steps 052/053; user's shelf sketch, IMG_7201 end, IMG_7164 rear,
    # rama triangulation): the wedge's rear face drops from the peak all the
    # way to the body top, leaning back RL (from vertical); behind its foot the
    # body top runs on as a shelf to the body's rounded rear edge, and the
    # body's back face (vents, DIN sockets) leans back LEAN toward the foot.
    # The body top H (52 mm) is the height that best fits rama's and
    # binarysequence's foot and rear-edge marks together; shelf 21.8 mm.
    w0,pk,PZ,RL,LEAN=f+.010,f+.165,.077,math.radians(36),.0015
    foot=pk+(PZ-H)*math.tan(RL)
    def bf(z):return R-(z-Z0-RC)/(H-Z0-2*RC)*LEAN
    slope=(PZ-H)/(pk-w0)
    def top(y):return max(H,H+(y-w0)*slope)
    def ell(cy_,cz,a,b,a0,a1,n=12):return [(cy_+a*math.cos(math.radians(a0+(a1-a0)*i/n)),cz+b*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
    # Rounded-rectangle ends: four 7 mm corners, a plumb front face and a back
    # face leaning LEAN.
    front=ell(f+RC,H-RC,RC,RC,90,180,4)+ell(f+RC,Z0+RC,RC,RC,180,270,4)
    rear=ell(R-RC,Z0+RC,RC,RC,-90,0,4)+ell(R-LEAN-RC,H-RC,RC,RC,0,90,4)
    dip=f+.130
    body_out=rear+front
    # Under the well the body's top dips below the well floor.
    body_mid=rear+[(dip,H),(wy0,deck(wy0)-.003),(wy0,H)]+front
    # Closed prisms (ends and middle) keep the meshes manifold, so normals
    # recalculate outward; no bevel, so the joins are invisible coplanar faces.
    for x0,x1,prof in [(-.212,wl,body_out),(wl,wr,body_mid),(wr,.212,body_out)]:profile('CPU silver lower body',x0,x1,prof,silver,0)
    # The wedge, its base 6 mm down inside the body; ends 0.5 mm inside the
    # body's ends, so no coincident faces for the AO bake.
    back=[(foot,H-.006),(foot,H),(pk,PZ)]
    wedge_out=[(w0,H),(w0+.001,H-.006)]+back
    wedge_mid=[(wy1,H-.006)]+back+[(wy1,top(wy1))]
    for x0,x1,prof in [(-.2115,wl,wedge_out),(wl,wr,wedge_mid),(wr,.2115,wedge_out)]:profile('CPU silver slanted top',x0,x1,prof,silver,0)
    # Dark seam round the lower body.
    def outline(off,rc=.001):
        pts=[]
        for cx,cyy,a0 in [(.212-rc,R-rc,0),(-.212+rc,R-rc,90),(-.212+rc,f+rc,180),(.212-rc,f+rc,270)]:
            for j in range(3):
                a=math.radians(a0+j*45);pts.append((cx+(rc+off)*math.cos(a),cyy+(rc+off)*math.sin(a)))
        return pts
    o_out=outline(.0006);o_in=outline(-.003);m=len(o_out)
    verts=[(x,y,z) for ring_,z in [(o_out,SZ-.0006),(o_out,SZ+.0006),(o_in,SZ+.0006),(o_in,SZ-.0006)] for x,y in ring_]
    faces=[(r*m+i,r*m+(i+1)%m,((r+1)%4)*m+(i+1)%m,((r+1)%4)*m+i) for r in range(4) for i in range(m)]
    mesh('CPU lower dark seam',verts,faces,charcoal)
    def rrect(x0,x1,y0,y1,r,n=4):
        pts=[]
        for cx,cyy,a0 in [(x1-r,y0+r,270),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)]:
            pts+=[(cx+r*math.cos(math.radians(a0+90*i/n)),cyy+r*math.sin(math.radians(a0+90*i/n))) for i in range(n+1)]
        return pts
    def fillet(name,x,y,sx,sy,r,ztop,zbot,material,n=4):
        # Fills a rectangular recess corner (x,y) to a radius r; (sx,sy) points into the recess.
        cx,cyy=x+sx*r,y+sy*r;a0=math.degrees(math.atan2(0,-sx));a1=math.degrees(math.atan2(-sy,0))
        if a1-a0>180:a1-=360
        if a0-a1>180:a1+=360
        pts=[(x,y)]+[(cx+r*math.cos(math.radians(a0+(a1-a0)*i/n)),cyy+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
        k=len(pts);verts=[(px,py,ztop(py)) for px,py in pts]+[(px,py,zbot(py)) for px,py in pts]
        faces=[tuple(range(k)),tuple(reversed(range(k,2*k)))]+[(i,k+i,k+(i+1)%k,(i+1)%k) for i in range(k)]
        mesh(name,verts,faces,material)
    # Rounded well corners: silver fillets in the rim's corners, black walls round them.
    rw=.012
    for x,y,sx,sy in [(wl,wy0,1,1),(wr,wy0,-1,1),(wr,wy1,-1,-1),(wl,wy1,1,-1)]:
        fillet('CPU well corner fillet',x,y,sx,sy,rw,lambda yy:top(yy)+.0002,lambda yy:deck(yy)+.003,silver)
    ring=[]
    for inset in (0,.001):
        path=rrect(wl+inset,wr-inset,wy0+inset,wy1-inset,rw-inset)
        ring+=[(x,y,top(y)+.0002) for x,y in path]
    for inset in (0,.001):
        path=rrect(wl+inset,wr-inset,wy0+inset,wy1-inset,rw-inset)
        ring+=[(x,y,deck(y)+.003) for x,y in path]
    m=len(path);faces=[]
    for i in range(m):
        j=(i+1)%m
        faces+=[(i,j,2*m+j,2*m+i),(m+i,3*m+i,3*m+j,m+j),(i,m+i,m+j,j),(2*m+i,2*m+j,3*m+j,3*m+i)]
    mesh('CPU black well walls',ring,faces,charcoal)
    def deck_box(name,x0,x1,y0,y1,top_offset,thick,material,bevel=.001):
        y=(y0+y1)/2;o=box(name,((x0+x1)/2,y,deck(y)+top_offset-thick/2),(x1-x0,(y1-y0)/math.cos(angle),thick),material,bevel);o.rotation_euler.x=angle
    deck_box('CPU inset black keyboard surround',wl,wr,wy0,wy1,.005,.008,charcoal,.002)
    # Key beds sunk below a raised plateau: the main bed is L-shaped (a step
    # right of the space bar, under the right SHIFT); the keypad has its own.
    # Rows from the fit: number row centre f+122, 19.8 mm row pitch, space bar f+37.
    layout=json.loads((ROOT/'models/trs80-keyboard.json').read_text())
    pitch=layout['pitch_m'];row_pitch=layout['row_pitch_m'];ky0=f+.122
    def row_y(r):return ky0-r*row_pitch
    mb0,mb1,sb0=row_y(3.5),row_y(0)+.0125,row_y(4.3)-.012
    px0,px1,py0,py1=.118,.185,row_y(3.5)-.0115,row_y(.5)+.0115
    deck_box('keyboard recessed key bed',-.182,.098,mb0,mb1,.0055,.001,dark,0)
    deck_box('keyboard space bar bed',-.182,.044,sb0,mb0+.001,.0055,.001,dark,0)
    deck_box('keypad recessed key bed',px0,px1,py0,py1,.0055,.001,dark,0)
    for x0,x1,y0,y1 in [(wl,-.182,wy0,wy1),(-.182,wr,wy0,sb0),(-.182,wr,mb1,wy1),(.044,.098,sb0,mb0),
                        (.098,px0,sb0,mb1),(px0,px1,sb0,py0),(px0,px1,py1,mb1),(px1,wr,sb0,mb1)]:
        deck_box('CPU keyboard well plateau',x0,x1,y0,y1,.010,.005,charcoal,0)
    for x,y,sx,sy in [(-.182,mb1,1,-1),(.098,mb1,-1,-1),(.098,mb0,-1,1),(-.182,sb0,1,1),(.044,sb0,-1,1),
                      (px0,py0,1,1),(px1,py0,-1,1),(px1,py1,-1,-1),(px0,py1,1,-1)]:
        fillet('CPU key bed corner fillet',x,y,sx,sy,.006,lambda yy:deck(yy)+.010,lambda yy:deck(yy)+.0055,charcoal,3)
    # Stock Model I layout and legends, key by key from the photos: models/trs80-keyboard.json.
    for i,k in enumerate(layout['keys']):
        x=k['col']*pitch;y=row_y(k['row'])
        name=('keypad ' if k['group']=='keypad' else 'CPU ')+k['label']+' key '+str(i)
        trs_key(name,x,y,deck(y)+.008,k['width']*pitch-.002,k.get('cell'),atlas,k['ivory'])
    # Small Radio Shack | TRS-80 | MICROCOMPUTER SYSTEM strip behind the number row.
    # It sits on a black facet at the back of the recess (binarysequence):
    # the recess runs back past the number row and rises to the gray rim.
    # Fit: badge centre f+143, about 7 mm deep.
    yf,yb=f+.1375,wy1;fz0,fz1=deck(yf)+.010,top(yb)-.0003
    profile('CPU black badge facet',wl+.001,wr-.001,[(yf,fz0),(yb,fz1),(yb,deck(yb)+.005),(yf,deck(yf)+.005)],charcoal,0)
    facet=math.atan2(fz1-fz0,yb-yf);n_=(-math.sin(facet),math.cos(facet))
    trs_plate('CPU model badge',(-.001,(yf+yb)/2+.0006*n_[0],(fz0+fz1)/2+.0006*n_[1]),.110,.008,badges['cpu'],(facet,0,0))
    cyl('CPU power LED',(.104,f+.045,deck(f+.045)+.0105),.0034,.002,RED,(0,-math.sin(angle),math.cos(angle)),24)
    # Vents high on the body's back face, under the shelf's rear edge.
    tilt=math.atan2(LEAN,H-Z0-2*RC);nrm=(math.cos(tilt),math.sin(tilt))
    vz=.034;vy=bf(vz)+.0004*nrm[0];vz+=.0004*nrm[1]
    for i in range(38):
        v=box('CPU rear vent '+str(i),(-.1165+i*.0055,vy,vz),(.0025,.0012,.016),dark,0);v.rotation_euler.x=tilt
    for x in (-.18,.18):
        for y in (cy-.07,cy+.07):cyl('CPU rubber foot',(x,y,.0012),.010,.0024,RUBBER,(0,0,1),20)
    # DIN sockets on the back, observed in the museum object description.
    for x in (.11,.145,.18):
        cyl('CPU rear DIN socket',(x,bf(.030)+.0008,.030),.006,.002,dark,(0,1,0),24)
        for i in range(5):
            a=i*math.tau/5;cyl('CPU DIN pin',(x+.003*math.cos(a),bf(.030)+.002,.030+.003*math.sin(a)),.00055,.001,CHROME,(0,1,0),8)
    trs_own(group,start)

    # Expansion interface: shallow front section with a raised rear monitor shelf.
    group=trs_group('expansion interface assembly');start=len(PARTS)
    # Front from the step-053 fit (rama, flominator, jueden): the front face
    # stands z 18..93 above a dark recessed base; vents in a band near its
    # top, a 64 mm badge at the right; x relative to the EI's own centre.
    profile('EI enclosure',-.212,.212,[(.005,.018),(.212,.018),(.212,.110),(.105,.110),(.105,.093),(.005,.093)],silver,.004)
    box('EI recessed base',(0,.108,.0105),(.410,.196,.017),charcoal,.001)
    box('EI front fascia',(0,.003,.0555),(.408,.004,.075),silver,.002)
    # Front after flominator: a cover at the left, a round hole, and a central
    # opening with the black card-edge connector inside.
    x,w=-.1535,.095;cz=.0498
    box('EI removable connector cover',(x,-.0005,cz),(w,.003,.032),silver,.0008)
    for side in (-1,1):box('EI cover seam',(x+side*w/2,-.002,cz),(.0007,.001,.030),charcoal,0)
    cyl('EI front round hole',(-.0733,.0005,.0485),.004,.002,dark,(0,-1,0),20)
    box('EI front connector opening',(0,.0005,.0512),(.089,.002,.033),dark,0)
    box('EI front card edge connector',(0,-.0002,.048),(.074,.003,.015),charcoal,.0005)
    for i in range(18):box('EI connector contact',(-.0306+i*.0036,-.0018,.048),(.0016,.0005,.005),CHROME,0)
    # Flominator: the ventilation slots are a band across the top of the front face.
    for i in range(32):box('EI front ventilation slot '+str(i),(-.125+i*.00565,.0007,.0776),(.0023,.001,.011),dark,0)
    trs_plate('EI front badge',(.1466,-.0005,.0551),.0515,.0636,badges['expansion'])
    for side in (-1,1):
        box('EI side port surround',(side*.213,.137,.055),(.002,.045,.020),charcoal,.001)
        box('EI card edge connector',(side*.214,.137,.055),(.001,.035,.005),dark,0)
    trs_own(group,start);group.location.y=-.040

    # Silver RCA-derived monitor: open front ring, tapered rear shell, convex CRT.
    group=trs_group('video monitor assembly');start=len(PARTS);z0=.114
    # Reference GLB depth slices: front width ~0.505 source units, rear
    # ~0.475; roof falls 0.074 source units (~58 mm at the 0.79 alignment).
    # Preserve the 400 mm front, with a curved shoulder and a 66 mm rear drop.
    sections=[(.013,.400,0,.280,.008),(.033,.400,0,.280,.010),(.180,.398,.010,.260,.012),(.270,.392,.018,.232,.016),(.310,.376,.022,.214,.019)]
    def cabinet_ring(y,w,bottom,top,r):
        pts=[]
        # Counter-clockwise around the X/Z section, rounded corners.
        for cx,cz,start_angle in [(w/2-r,top-r,0),(-w/2+r,top-r,90),(-w/2+r,bottom+r,180),(w/2-r,bottom+r,270)]:
            for j in range(7):
                angle=math.radians(start_angle+j*90/6)
                pts.append((cx+r*math.cos(angle),y,z0+cz+r*math.sin(angle)))
        return pts
    verts=[point for section in sections for point in cabinet_ring(*section)];n=28
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(sections)-1) for i in range(n)]
    faces.append(tuple(range((len(sections)-1)*n,len(sections)*n)))
    shell=mesh('monitor rounded sloping cabinet',verts,faces,silver)
    for face in shell.data.polygons:face.use_smooth=True
    # A separate thin, dark inset follows the roof, bounded by silver shoulders.
    roof=mat('monitor dark brown roof insert',(.045,.028,.016),.08,.36)
    verts=[]
    for y,w,bottom,top,r in sections:verts.extend([(-w/2+.018,y,z0+top+.0005),(w/2-.018,y,z0+top+.0005)])
    mesh('monitor recessed sloping roof insert',verts,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(len(sections)-1)],roof)
    box('monitor bottom silver rail',(0,.025,z0+.013),(.388,.031,.026),silver,.004)
    # Front (flominator, jueden): a silver frame round one black face panel that
    # holds the CRT and the badge column; below it a silver strip with one row of
    # tall grille slots and the controls.
    ring_pts=cabinet_ring(.012,.400,0,.280,.008)+cabinet_ring(.012,.374,.040,.272,.004)
    mesh('monitor silver front frame',ring_pts,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],silver)
    box('monitor lower fascia',(0,.008,z0+.020),(.386,.012,.040),silver,.002)
    for i in range(37):box('monitor lower grille slot',(-.125+i*.0051,.0012,z0+.020),(.0022,.001,.018),dark,.0005)
    box('monitor right control fascia',(.142,.011,z0+.156),(.084,.010,.232),charcoal,.002)
    for name,x,z,w,h in [('CRT left border',-.1805,.156,.015,.234),('CRT right border',.098,.156,.006,.234),('CRT top border',-.039,.2645,.274,.017),('CRT bottom border',-.039,.0425,.274,.007)]:
        box(name,(x,.009,z0+z),(w,.016,h),charcoal,.001)
    # Rounded-rectangle rings form the actual deep, sloping CRT bezel.
    def ring(w,h,y,z,r=5,n=48):
        points=[]
        for i in range(n):
            a=math.tau*i/n;c=math.cos(a);s=math.sin(a)
            points.append((-.039+w/2*math.copysign(abs(c)**(2/r),c),y,z+h/2*math.copysign(abs(s)**(2/r),s)))
        return points
    n=48;outer=[]
    for i in range(n):
        a=math.tau*i/n;c=math.cos(a);ss=math.sin(a);r=max(abs(c),abs(ss))
        outer.append((-.039+.135*c/r,.003,z0+.151+.108*ss/r))
    inner=ring(.245,.200,.026,z0+.151,r=3.8)
    o=mesh('deep rounded CRT bezel',outer+inner,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],charcoal)
    for face in o.data.polygons:face.use_smooth=True
    # Glass rings bow forward smoothly. No emissive image: source screen is off.
    verts=[(-.039,.009,z0+.151)];rings=7
    for j in range(1,rings+1):
        t=j/rings;verts.extend(ring(.244*t,.199*t,.009+.017*t*t,z0+.151,r=3.8))
    faces=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for j in range(rings-1):
        a=1+j*n;b=a+n;faces.extend([(a+i,b+i,b+(i+1)%n,a+(i+1)%n) for i in range(n)])
    glass=mesh('convex smoked CRT glass',verts,faces,screen)
    for face in glass.data.polygons:face.use_smooth=True
    trs_plate('monitor model badge',(.140,.0055,z0+.160),.056,.070,badges['monitor'])
    cyl('monitor power button bezel',(.140,.003,z0+.226),.007,.005,edge_silver,(0,-1,0),32)
    cyl('monitor red power button',(.140,-.0002,z0+.226),.0048,.004,RED,(0,-1,0),32)
    for x in (.118,.142):
        cyl('monitor control bezel',(x,-.0005,z0+.020),.0062,.003,CHROME,(0,-1,0),24)
        cyl('monitor black control knob',(x,-.003,z0+.020),.0042,.007,charcoal,(0,-1,0),24)
        box('monitor knob index',(x,-.007,z0+.022),(.0007,.0005,.003),WHITE,0)
    cyl('monitor front video socket',(.168,-.0005,z0+.020),.0043,.004,CHROME,(0,-1,0),24)
    for side in (-1,1):
        for i in range(12):box('monitor side cooling slot',(side*(.1995-max(0,.15+i*.009-.180)*.033),.15+i*.009,z0+.205),(.0007,.003,.016),dark,0)
    for i in range(25):box('monitor rear ventilation',( -.15+i*.012,.3105,z0+.160),(.004,.0008,.032),dark,0)
    for x in (-.14,.14):box('monitor foot',(x,.09,z0-.004),(.045,.05,.010),RUBBER,.003)
    trs_own(group,start);group.location.y=-.040

    # Radio Shack Mini Disk drives standing upright left of the interface and
    # monitor, as on the keypad Model I in the jueden photo (the user's machine
    # has a 5.25-inch floppy). Museum enclosure 325 x 155 x 90 mm on its narrow
    # side. Front from the photo: dark body with a thin bright edge, black front,
    # full-height media slot, door recess with a vertical latch, LED top left,
    # badge bottom left.
    group=trs_group('mini disk drive assembly');start=len(PARTS);dy=.168
    def mini_disk(dx):
        box('disk dark enclosure',(dx,dy,.084),(.090,.325,.155),charcoal,.002)
        box('disk bright front edge',(dx,dy-.1625,.084),(.0885,.004,.1535),edge_silver,0)
        box('disk black front bezel',(dx,dy-.165,.084),(.085,.009,.150),dark,.001)
        f=dy-.1695
        def X(u):return dx-.0425+u*.085
        def Z(v):return .159-v*.150
        box('disk vertical media opening',(X(.565),f-.0003,.084),(.005,.002,.135),RUBBER,0)
        box('disk door recess',(X(.56),f-.0004,Z(.49)),(.058,.002,.036),RUBBER,0)
        box('disk closed latch handle',(X(.85),f-.003,Z(.465)),(.004,.006,.026),charcoal,.0008)
        cyl('disk activity LED',(X(.30),f-.0005,Z(.23)),.0023,.002,RED,(0,-1,0),16)
        trs_plate('disk model badge',(X(.245),f-.0008,Z(.815)),.038,.050,badges['disk'])
        box('disk ribbon port',(dx,dy+.1630,.085),(.050,.002,.007),dark,0)
        for x in (dx-.030,dx+.030):
            for y in (dy-.13,dy+.13):box('disk rubber foot',(x,y,.004),(.012,.018,.007),RUBBER,0)
    for dx in (-.272,-.367):mini_disk(dx)
    trs_own(group,start);group.location.y=-.040

    # Visible ribbon and two loose cable runs, following the photo, not its glare.
    group=trs_group('interconnect cables');start=len(PARTS)
    verts=[]
    for x,y,z in [(-.160,-.128,.068),(-.162,-.090,.035),(-.163,-.042,.024),(-.164,-.030,.042)]:verts.extend([(x-.022,y,z),(x+.022,y,z)])
    mesh('CPU to expansion flat ribbon',verts,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(3)],mat('ribbon gray PVC',(.38,.40,.39),0,.7))
    trs_cable('monitor signal cable',[(.168,-.044,z0+.020),(.167,-.065,.085),(.148,-.075,.02),(.13,-.13,.014),(.17,-.16,.045),(.18,-.132,.043)],.0026,charcoal)
    trs_cable('expansion to disk cable',[(-.214,.097,.055),(-.232,.110,.030),(-.240,.230,.015),(-.262,.320,.030),(-.272,.296,.085)],.0035,charcoal)
    trs_own(group,start)
