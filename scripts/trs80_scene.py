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
    silver=mat('TRS-80 silver painted ABS',(.570,.552,.441),.85,.26)  # monitor only
    # Keyboard and EI case, two-tone (step 054, user: "a mix of darker gray and
    # silver accents"): sampled in rama IMG_7206, 7201 and 7205 against the
    # white wall/table, the upper shells (top, wedge, upper end and front
    # faces, EI top and risers) are a darker gray and the lower shells below
    # the seam and the EI's left-end cover panels a brighter silver, both
    # near neutral; a faint warm lean kept (user: "warm white lighting, almost
    # hints of bronze but mostly gray").
    case_dark=mat('TRS-80 dark gray ABS',(.25,.245,.232),.3,.40)
    case_silver=mat('TRS-80 silver ABS accents',(.56,.55,.51),.85,.26)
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
    # Step 057: the well's right edge re-marked on the silver edge (binarysequence,
    # jueden, img7163 had it inside the gutter); the re-solve widens the recess 1%
    # (x scale 1.01): wl -.1888 -> -.1905, wr .1922 -> .1941.
    wy0,wy1,wl,wr=f+.0137,f+.1485,-.1905,.1941;H=.052;Z0=.002;SZ=.022;RC=.007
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
    # Split at the seam: silver lower shell, dark gray upper shell.
    def clip(poly,below):
        out=[]
        for i in range(len(poly)):
            P,Q=poly[i],poly[(i+1)%len(poly)];a,b=(P[1]<=SZ)==below,(Q[1]<=SZ)==below
            if a:out.append(P)
            if a!=b:t=(SZ-P[1])/(Q[1]-P[1]);out.append((P[0]+t*(Q[0]-P[0]),SZ))
        return out
    for x0,x1,prof in [(-.212,wl,body_out),(wl,wr,body_mid),(wr,.212,body_out)]:
        profile('CPU silver lower shell',x0,x1,clip(prof,True),case_silver,0)
        profile('CPU gray upper shell',x0,x1,clip(prof,False),case_dark,0)
    # The wedge, its base 6 mm down inside the body; ends 0.5 mm inside the
    # body's ends, so no coincident faces for the AO bake.
    back=[(foot,H-.006),(foot,H),(pk,PZ)]
    wedge_out=[(w0,H),(w0+.001,H-.006)]+back
    wedge_mid=[(wy1,H-.006)]+back+[(wy1,top(wy1))]
    for x0,x1,prof in [(-.2115,wl,wedge_out),(wl,wr,wedge_mid),(wr,.2115,wedge_out)]:profile('CPU gray slanted top',x0,x1,prof,case_dark,0)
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
    # Rounded well corners: gray fillets in the rim's corners, black walls round them.
    rw=.012
    for x,y,sx,sy in [(wl,wy0,1,1),(wr,wy0,-1,1),(wr,wy1,-1,-1),(wl,wy1,1,-1)]:
        fillet('CPU well corner fillet',x,y,sx,sy,rw,lambda yy:top(yy)+.0002,lambda yy:deck(yy)+.003,case_dark)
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
    # Step 057 (note 20261228-144115 "add shape around keyboard"): the key beds sit
    # in a raised black plateau with a rounded edge that stops short of the well's
    # walls, leaving a lower black gutter round it (binarysequence, davejones,
    # IMG_7163, the commons Microcomputer photo). Measured against the key pitch:
    # main bed 1 mm outside the UP key (left edge -.182 -> -.176); the keypad 5 mm
    # further left (fit 'pad' group; BREAK->7 is 52-54 mm in davejones, jueden and
    # the Microcomputer photo, was 61) and its bed 3 mm round the keys (fit bed
    # width 63.6 mm; davejones 63.7), .118..185 -> .1155..1765; plateau margin
    # 7-7.5 mm outside the beds (davejones 7.6), so its outer edge x -.183..184
    # (fit 'rim' group -.183/.183), front f+.020 (davejones: 5.6 mm in front of the
    # space bar bed; the fit's +12 mm trades against height), gutter 7.5 mm left,
    # 10 mm right and 6 mm front (davejones 7, 9.5, 7.6), the plateau 3.2 mm above the
    # gutter floor, 6 mm front corners, a 1.5 mm chamfered edge.
    KPX=-.005;bx0=-.176
    px0,px1,py0,py1=.1155,.1765,row_y(3.5)-.0115,row_y(.5)+.0115
    rx0,rx1,ry0,ry1,rr_,ch=-.183,.184,f+.020,f+.1375,.006,.0015
    deck_box('keyboard recessed key bed',bx0,.098,mb0,mb1,.0055,.001,dark,0)
    deck_box('keyboard space bar bed',bx0,.044,sb0,mb0+.001,.0055,.001,dark,0)
    deck_box('keypad recessed key bed',px0,px1,py0,py1,.0055,.001,dark,0)
    for x0,x1,y0,y1 in [(.044,.098,sb0,mb0),(.098,px0,sb0,mb1),(px0,px1,sb0,py0),(px0,px1,py1,mb1)]:
        deck_box('CPU keyboard well plateau',x0,x1,y0,y1,.010,.005,charcoal,0)
    # The plateau's outer band, from the beds' bounding rectangle out to the
    # rounded outline, then the chamfer and the outer wall down to the gutter.
    def rim_path(x0,x1,y0,y1,rf,rb,n=5):
        pts=[]
        for cx,cyy,r,a0 in [(x1-rf,y0+rf,rf,270),(x1-rb,y1-rb,rb,0),(x0+rb,y1-rb,rb,90),(x0+rf,y0+rf,rf,180)]:
            pts+=[(cx+r*math.cos(math.radians(a0+90*i/n)),cyy+r*math.sin(math.radians(a0+90*i/n))) for i in range(n+1)]
        return pts
    loops=[(rim_path(bx0,px1,sb0,mb1,1e-4,1e-4),.010),(rim_path(rx0+ch,rx1-ch,ry0+ch,ry1,rr_-ch,1e-4),.010),
           (rim_path(rx0,rx1,ry0,ry1,rr_,1e-4),.010-ch),(rim_path(rx0,rx1,ry0,ry1,rr_,1e-4),.0045)]
    verts=[(x,y,deck(y)+dz) for path,dz in loops for x,y in path];m=len(loops[0][0])
    faces=[(k*m+i,k*m+(i+1)%m,(k+1)*m+(i+1)%m,(k+1)*m+i) for k in range(3) for i in range(m)]
    mesh('CPU keyboard plateau rounded rim',verts,faces,charcoal)
    # Gutter floor 3.2 mm below the plateau top (davejones: the plateau's front
    # face shows about 3.8 mm), from the rim out to the well walls; the black
    # surround under the key beds stays 5 mm down.
    loops=[rim_path(rx0,rx1,ry0,ry1,rr_,1e-4),rim_path(wl+.001,wr-.001,wy0+.001,wy1-.001,rw-.001,rw-.001)]
    verts=[(x,y,deck(y)+.0068) for path in loops for x,y in path];m=len(loops[0])
    mesh('CPU keyboard gutter floor',verts,[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(m)],charcoal)
    for x,y,sx,sy in [(bx0,mb1,1,-1),(.098,mb1,-1,-1),(.098,mb0,-1,1),(bx0,sb0,1,1),(.044,sb0,-1,1),
                      (px0,py0,1,1),(px1,py0,-1,1),(px1,py1,-1,-1),(px0,py1,1,-1)]:
        fillet('CPU key bed corner fillet',x,y,sx,sy,.006,lambda yy:deck(yy)+.010,lambda yy:deck(yy)+.0055,charcoal,3)
    # Stock Model I layout and legends, key by key from the photos: models/trs80-keyboard.json.
    for i,k in enumerate(layout['keys']):
        x=k['col']*pitch+(KPX if k['group']=='keypad' else 0);y=row_y(k['row'])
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

    # Expansion interface (step 054, feedback 20261223-083917): measured in
    # rama IMG_7206 (full size, camera from the landmark fit), 7199 (front),
    # 7205/7201 (ends), 7207 (front-left close-up), jueden and flominator.
    # A box 424 x 207 mm, its top at z 89, a lower shell z 13..29 under the
    # seam; the top front and rear edges are rounded (12 mm radius: 7201/7205 end
    # profiles about 8-10, the bob edge fit 14; user's side sketch 20261223-trs80-ei-shot) and the
    # vent slots run over the front rounding; two low risers on the top,
    # along the left and right edges, 0.79 of the depth long and nearly
    # centred (gaps 26 mm front, 16 mm rear), carry the monitor at z 107. Front, left to right: an open slot
    # with a board's gold card edge inside, a round hole, a recessed panel
    # down to the seam, the badge. The left end has two cover panels.
    group=trs_group('expansion interface assembly');start=len(PARTS)
    F,ZB,ZS,ZT,RE=.005,.013,.029,.089,.012
    def arc_(cy_,cz,r,a0,a1,n=6):return [(cy_+r*math.cos(math.radians(a0+(a1-a0)*i/n)),cz+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
    profile('EI gray upper shell',-.212,.212,[(F,ZS),(.212,ZS)]+arc_(.212-.008,ZT-.008,.008,0,90,4)+arc_(F+RE,ZT-RE,RE,90,180),case_dark,.003)
    profile('EI silver lower shell',-.212,.212,[(F,ZB),(.212,ZB),(.212,ZS),(F,ZS)],case_silver,.003)
    box('EI shell seam',(0,(F+.212)/2,ZS),(.4235,.2085,.0012),charcoal,.0004)
    for x in (-.17,.17):
        for y in (.04,.18):cyl('EI rubber foot',(x,y,(ZB+.002)/2),.010,ZB-.002,RUBBER,(0,0,1),16)
    # Risers (flominator, rama, bob edge fit; user note 20261223-094858): two
    # low blocks set inboard, x 108..173 mm either side (jueden, flominator) with deck outboard
    # of them (the screw holes), base y 26..191 mm from the front, 9 mm high;
    # the monitor's feet stand on them (feet 9 mm, monitor body at z 107).
    for side in (-1,1):
        x0_,x1_=(-.173,-.108) if side<0 else (.108,.173)
        b=[(x0_,F+.0265),(x1_,F+.0265),(x1_,.1957),(x0_,.1957)];t_=[(x0_+.004,F+.0325),(x1_-.004,F+.0325),(x1_-.004,.1927),(x0_+.004,.1927)]
        mesh('EI monitor riser',[(x,y,ZT-.001) for x,y in b]+[(x,y,.098) for x,y in t_],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],case_dark)
    for x in (-.195,.195):
        for y in (F+.030,.190):cyl('EI top screw hole',(x,y,ZT+.0003),.003,.001,dark,(0,0,1),12)
    # Vent band on the chamfer (7199, 7207): 31 slots over x -145..+58 mm.
    # Each slot runs from the top over the rounding down the face (7207: about
    # 20 mm long). Counted in flominator, jueden and 7199: 32 slots, x
    # -144.5..+55.5, 6.45 mm pitch, 2.5 mm wide, lining up slot for slot with
    # the monitor's grille above it (user note 20261223-094858).
    path=[(F+RE+.005,ZT+.0004),(F+RE,ZT+.0004)]+[(F+RE+(RE+.0004)*math.cos(math.radians(a)),ZT-RE+(RE+.0004)*math.sin(math.radians(a))) for a in (112.5,135,157.5)]+[(F-.0004,ZT-RE),(F-.0004,ZT-RE-.005)]
    verts=[];faces=[];n=len(path)
    for i in range(32):
        x=-.1445+i*.00645;o=len(verts)
        for y,z in path:verts+=[(x-.00125,y,z),(x+.00125,y,z)]
        faces+=[(o+2*j,o+2*j+2,o+2*j+3,o+2*j+1) for j in range(n-1)]
    mesh('EI rounded edge vent slots',verts,faces,dark)
    # Open slot, x -203..-106, z 23..60, the gold card edge near its top.
    box('EI front open slot',(-.1545,F-.0003,.0415),(.097,.001,.037),dark,0)
    box('EI slot board edge',(-.142,F-.0012,.0585),(.062,.002,.0016),mat('TRS-80 board laminate',(.30,.22,.10),0,.6),0)
    gold=mat('TRS-80 gold card fingers',(.95,.68,.32),1,.3)
    for i in range(18):box('EI slot card finger',(-.142-.0263+i*.0031,F-.0013,.0545),(.0017,.0005,.0055),gold,0)
    cyl('EI front round hole',(-.073,F-.0002,.041),.0053,.001,dark,(0,-1,0),20)
    # Recessed panel x -42..+50, z 29 (the seam) .. 61: a seam frame round it.
    px0,px1,pz0,pz1=-.042,.050,ZS,.061
    for c,sz in [(((px0+px1)/2,pz1),(px1-px0,.0009)),(((px0+px1)/2,pz0+.0008),(px1-px0,.0009)),((px0,(pz0+pz1)/2),(.0009,pz1-pz0)),((px1,(pz0+pz1)/2),(.0009,pz1-pz0))]:
        box('EI recessed panel seam',(c[0],F-.0002,c[1]),(sz[0],.0006,sz[1]),charcoal,0)
    box('EI badge dark surround',(.145,F-.0003,.051),(.058,.0008,.066),charcoal,0)
    trs_plate('EI front badge',(.145,F-.0009,.051),.054,.062,badges['expansion'])
    # Left end (rama, 7205): two silver cover panels, y 8..94 and 113..196 mm from the front.
    for y0_,y1_ in ((F+.008,F+.094),(F+.113,F+.196)):
        box('EI left end cover panel',(-.2124,(y0_+y1_)/2,.0485),(.0010,y1_-y0_,.035),case_silver,.0003)
    # The step-053 fit: the EI (with the monitor on it) sits 27 mm further
    # forward and 8 mm right of the old placement.
    trs_own(group,start);group.location=(.008,-.067,0)

    # Silver RCA-derived monitor: open front ring, tapered rear shell, convex CRT.
    group=trs_group('video monitor assembly');start=len(PARTS);z0=.107  # on the step-054 risers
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
    # Grille (flominator, jueden; step 054): 32 slots over the EI's vent band,
    # x -144.5..+55.5 at 6.45 mm, about 3 mm wide and 28 mm tall.
    for i in range(32):box('monitor lower grille slot',(-.1445+i*.00645,.0012,z0+.020),(.0031,.001,.028),dark,.0005)
    # Step 057 (notes 20261228-144330 "button should be higher", -144352 "badge
    # should be higher"): measured in jueden, davejones and HFU_2192 as fractions of
    # the black face's height (its bottom edge z0+.040 to its top z0+.272), so
    # the photos' scale does not matter: a raised black plate 75-77 mm wide,
    # 0.065-0.072 .. 0.787-0.804 (z0+.056..224), carries the badge near its top;
    # the power button sits above the plate on the black face itself.
    box('monitor right black face',(.144,.014,z0+.156),(.086,.006,.232),charcoal,.001)
    box('monitor right control fascia',(.140,.0085,z0+.140),(.076,.005,.168),charcoal,.002)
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
    # Badge: 0.428/0.43/0.413 .. 0.758/0.764/0.742 of the face (jueden, davejones,
    # HFU), 55 mm wide (jueden 54, davejones 55.7): z0+.138..215 (was .125..195).
    trs_plate('monitor model badge',(.140,.0055,z0+.1765),.055,.077,badges['monitor'])
    # Power button at 0.862/0.876/0.86 of the face (jueden, davejones, HFU), 24-25
    # mm above the badge top: z0+.241 (was .226); on the black face, 5 mm behind
    # the old fascia front.
    cyl('monitor power button bezel',(.140,.008,z0+.241),.007,.005,edge_silver,(0,-1,0),32)
    cyl('monitor red power button',(.140,.0048,z0+.241),.0048,.004,RED,(0,-1,0),32)
    for x in (.118,.142):
        cyl('monitor control bezel',(x,-.0005,z0+.020),.0062,.003,CHROME,(0,-1,0),24)
        cyl('monitor black control knob',(x,-.003,z0+.020),.0042,.007,charcoal,(0,-1,0),24)
        box('monitor knob index',(x,-.007,z0+.022),(.0007,.0005,.003),WHITE,0)
    cyl('monitor front video socket',(.168,-.0005,z0+.020),.0043,.004,CHROME,(0,-1,0),24)
    for side in (-1,1):
        for i in range(12):box('monitor side cooling slot',(side*(.1995-max(0,.15+i*.009-.180)*.033),.15+i*.009,z0+.205),(.0007,.003,.016),dark,0)
    for i in range(25):box('monitor rear ventilation',( -.15+i*.012,.3105,z0+.160),(.004,.0008,.032),dark,0)
    for x in (-.1405,.1405):box('monitor foot',(x,.09,z0-.004),(.045,.05,.010),RUBBER,.003)  # centred on the EI risers (step 054)
    trs_own(group,start);group.location=(.008,-.067,0)  # moved with the EI (step 054)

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
    for x,y,z in [(-.160,-.128,.068),(-.158,-.100,.035),(-.156,-.074,.026),(-.155,-.061,.045)]:verts.extend([(x-.022,y,z),(x+.022,y,z)])
    mesh('CPU to expansion flat ribbon',verts,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(3)],mat('ribbon gray PVC',(.38,.40,.39),0,.7))
    trs_cable('monitor signal cable',[(.176,-.071,z0+.020),(.175,-.090,.085),(.156,-.10,.02),(.13,-.13,.014),(.17,-.16,.045),(.18,-.132,.043)],.0026,charcoal)
    trs_cable('expansion to disk cable',[(-.180,.146,.040),(-.215,.165,.025),(-.240,.230,.015),(-.262,.320,.030),(-.272,.296,.085)],.0035,charcoal)
    trs_own(group,start)
