"""Photo-led dual-monitor IBM PC. Front -Y, meters, Z up. See docs/pcdual.md."""
from mathutils import Matrix

def pc_group(name):
    g=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(g);g.parent=bpy.data.objects['IBM PC dual monitor workstation'];return g

def pc_own(g,start):
    bpy.context.view_layer.update()
    for o in PARTS[start:]:world=o.matrix_world.copy();o.parent=g;o.matrix_world=world

def pc_plate(name,loc,w,h,material,angle=math.pi/2):
    rotation=Matrix.Rotation(angle,4,'X')
    return decal(name,[Vector(loc)+rotation@Vector((x,y,0)) for x,y in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]],material)

def pc_text(name,body,loc,size,material,extrude=0,align='CENTER'):
    # Like console_scene.text(), with an optional extrude so lettering stands proud.
    data=bpy.data.curves.new(name,'FONT');data.body=body
    if FONT:data.font=FONT
    data.align_x=align;data.align_y='CENTER';data.size=size;data.extrude=extrude;data.resolution_u=4
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=(math.pi/2,0,0);register(o,material)
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH')
    return o

def pc_cable(name,points,radius,material):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=10;data.bevel_depth=radius;data.bevel_resolution=1
    sp=data.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
    for p,co in zip(sp.bezier_points,points):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);register(o,material)
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH')

def pc_round_ring(w,h,y,zc,r=.012):
    pts=[]
    for cx,cz,a in [(w/2-r,zc+h/2-r,0),(-w/2+r,zc+h/2-r,90),(-w/2+r,zc-h/2+r,180),(w/2-r,zc-h/2+r,270)]:
        for j in range(6):
            angle=math.radians(a+j*18);pts.append((cx+r*math.cos(angle),y,cz+r*math.sin(angle)))
    return pts

def pc_rrect(x0,x1,z0,z1,rt,rb,y):
    # Rounded rectangle in the XZ plane at depth y, 24 points in pc_round_ring's
    # order, with separate top and bottom corner radii.
    pts=[]
    for cx,cz,a,r in [(x1-rt,z1-rt,0,rt),(x0+rt,z1-rt,90,rt),(x0+rb,z0+rb,180,rb),(x1-rb,z0+rb,270,rb)]:
        for j in range(6):
            angle=math.radians(a+j*18);pts.append((cx+r*math.cos(angle),y,cz+r*math.sin(angle)))
    return pts

def pc_band(name,a,b,material):
    n=len(a);return mesh(name,a+b,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],material)

def pc_monitor(name,at,yaw,cream,black,badge):
    g=pc_group(name);start=len(PARTS);w=.370;h=.290
    # Wide CRT face, narrowing behind the tube with a falling roof.
    # Step 039: the rijcke photo's 5151 front corners round at about 25 mm.
    sections=[(-.125,.370,.290,.151,.028),(-.104,.370,.290,.151,.029),(.095,.344,.268,.148,.023),(.205,.306,.214,.135,.025)]
    n=24;verts=[p for y,sw,sh,zc,r in sections for p in pc_round_ring(sw,sh,y,zc,r)]
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)]+[tuple(range(3*n,4*n))]
    shell=mesh(name+' rounded CRT housing',verts,faces,cream)
    for face in shell.data.polygons:face.use_smooth=True
    # Spot-the-differences feedback 2026-12-20: the front is a raised outer rim
    # around a recessed panel; the screen opening and the logo/knob strip both
    # sit on that panel, 14 mm behind the rim face, not on the outermost front.
    ring=lambda a,b:[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    recess=.014;panel=-.128+recess
    outer=pc_round_ring(.366,.284,-.128,.151,.026)
    rim=pc_round_ring(.338,.256,-.128,.151,.020)
    mesh(name+' front cream rim',outer+rim,ring(outer,rim),cream)
    rim_back=pc_round_ring(.338,.256,panel,.151,.020)
    mesh(name+' rim inner wall',rim+rim_back,ring(rim,rim_back),cream)
    inner=[(x-.019,y,z) for x,y,z in pc_round_ring(.286,.234,panel,.151,.016)]
    mesh(name+' recessed front panel',rim_back+inner,ring(rim_back,inner),cream)
    # Sloped screen bezel from the panel back to the glass.
    back=[(x-.019,y,z) for x,y,z in pc_round_ring(.254,.199,panel+.016,.151,.014)]
    mesh(name+' deep screen bezel',inner+back,ring(inner,back),cream)
    # The control strip is a separate panel beside the screen: a seam divides them.
    box(name+' control strip seam',(.130,panel-.0003,.151),(.0012,.0006,.230),black,0)
    # Bowed CRT grid, blank (spot feedback 2026-12-22, user decision): dark,
    # slightly glossy, non-emissive glass. The mesh, its material name (so the
    # merged node stays 'static <monitor> green phosphor') and its UVs are kept
    # so a viewer can texture the screen at run time.
    material=mat(name+' green phosphor',(.018,.024,.022),0,.16)
    material.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.35
    verts=[];uv=[];nx=32;nz=24
    for j in range(nz+1):
        v=j/nz;z=(v-.5)*.198
        for i in range(nx+1):
            u=i/nx;x=(u-.5)*.253
            verts.append((x-.019,-.109+recess-.006*(1-(x/.1265)**2)*(1-(z/.099)**2),.151+z));uv.append((u,v))
    faces=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]
    o=mesh(name+' curved luminous CRT',verts,faces,material);layer=o.data.uv_layers.new()
    for loop in o.data.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    for face in o.data.polygons:face.use_smooth=True
    # Step 039: badge at about 92% of the screen height, as in both photos.
    pc_plate(name+' IBM badge',(.151,panel-.002,.234),.022,.026,badge)
    for z in (.123,.090):
        cyl(name+' contrast brightness collar',(.151,panel-.004,z),.008,.004,black,(0,-1,0),24)
        cyl(name+' contrast brightness knob',(.151,panel-.007,z),.0055,.009,black,(0,-1,0),24)
        box(name+' knob white index',(.151,panel-.012,z+.002),(.001,.0005,.004),WHITE,0)
    # Vent rows follow the sloped roof rather than floating over it.
    for row in range(2):
        y=.005+row*.041;roofz=.296-(y+.104)*(.014/.199)
        for i in range(43):box(name+' roof vent',(-.145+i*.0069,y,roofz+.0005),(.0022,.031,.001),black,.0003)
    for side in (-1,1):
        for i in range(11):box(name+' side vent',(side*(.185-(.04+i*.009+.104)*.013/.199),.04+i*.009,.207),(.001,.0025,.025),black,.0002)
        box(name+' rubber foot',(side*.135,-.015,.004),(.035,.12,.008),RUBBER,.002)
    box(name+' rear label',(0,.207,.10),(.095,.001,.038),black,.0003)
    for x in (-.03,.03):cyl(name+' rear cable grommet',(x,.207,.055),.006,.003,black,(0,1,0),16)
    pc_own(g,start);g.location=at;g.rotation_euler.z=math.radians(yaw)
    return g

# Spot feedback 2026-12-28 (notes 143340, 143405, photo pcdual/rijcke): Alt
# and Caps Lock are stepped keycaps. In the rijcke photo each has the raised,
# labelled top over the left ~60% of the cap (Alt 59%, Caps 62% measured) and a
# low flat shelf over the rest; Alt's shelf meets the space bar. Both sit
# beside the space bar, 1.5 units wide (Alt's top centre about 0.7 unit right of
# the left Shift's, as in the photo). Deskthority's Model F page confirms the
# family used stepped caps. Shelf height is a photo estimate, about half a key.
PC_STEPPED={'Alt':(-.141,1.5),'Caps':(.0832,1.5)}

def pc_key(k,index,atlas,cream,gray,cy):
    x=k['x'];y=cy+k['y'];w=k['width']*.019-.0015;d=.016;angle=math.radians(9)
    basez=.028+(k['y']+.08)*math.tan(angle);rot=Matrix.Rotation(angle,4,'X')
    material=gray if k['tone']=='gray' else cream
    if k['legend'] in PC_STEPPED:
        x,units=PC_STEPPED[k['legend']];w=units*.019-.0015;wt=.6*w
        shelf=[(u*ww/2,v*dd/2,z) for ww,dd,z in [(w,d,0),(w-.0015,d-.0015,.005)] for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
        o=mesh('keyboard '+k['legend']+' '+str(index)+' step shelf',[Vector((x,y,basez))+rot@Vector(v) for v in shelf],faces,material,.0004);o['keycap']=True
        x-=(w-wt)/2;w=wt
    center=Vector((x,y,basez))
    verts=[]
    for ww,dd,z in [(w,d,0),(w-.0015,d-.0015,.008),(w-.0035,d-.0035,.011)]:verts += [(u*ww/2,v*dd/2,z) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    verts.append((0,0,.0098));faces=[(3,2,1,0)]+[(r*4+i,r*4+(i+1)%4,(r+1)*4+(i+1)%4,(r+1)*4+i) for r in range(2) for i in range(4)]+[(8+i,8+(i+1)%4,12) for i in range(4)]
    o=mesh('keyboard '+k['legend']+' '+str(index),[center+rot@Vector(v) for v in verts],faces,material,.0004);o['keycap']=True
    o=decal('key legend '+str(index),[center+rot@Vector(v) for v in [(-w/2+.002,-d/2+.002,.0112),(w/2-.002,-d/2+.002,.0112),(w/2-.002,d/2-.002,.0112),(-w/2+.002,d/2-.002,.0112)]],atlas)
    layer=o.data.uv_layers.active
    for loop in o.data.loops:
        u,v=layer.data[loop.index].uv;layer.data[loop.index].uv=((index%8+u)/8,1-(index//8+1-v)/16)

def build_pcdual():
    cream=mat('PC warm beige textured ABS',(.54,.52,.44),.03,.55)
    keycream=mat('PC ivory keycaps',(.71,.69,.59),0,.43);keygray=mat('PC gray modifier keys',(.34,.34,.30),0,.48)
    black=mat('PC black drive and vent interiors',(.008,.012,.012),.04,.53)
    steel=mat('PC chassis powdercoat',(.40,.395,.34),.18,.55)
    badge=print_material('IBM printed metal badges','pcdual-ibm-badge.png')
    atlas=print_material('PC key legend atlas','pcdual-key-legends.png',True)
    g=pc_group('PC system unit');start=len(PARTS)
    # .496 wide so the pan's corners stay inside the bezel's rounded outline.
    box('5150 lower chassis',(0,0,.017),(.496,.410,.024),steel,.002)
    # Spot feedback 2026-12-28 (note 143507, photo pcdual/boffy): the front is
    # a separate bezel with rounded corners. On the near-frontal boffy photo
    # (0.655 mm/px from the 500 mm bezel width, 128.5..892 px) both top corners
    # round over 15-16 px: R 10 mm. Its front edge is rounded too and it stands
    # slightly proud of the cover, whose top side edges are also rounded
    # (rijcke photo). Bezel depth about 20 mm (rijcke, side face ~12 px at
    # 0.63 mm/px, foreshortened ~0.38). Bottom corners are hidden in both
    # photos: R 5 mm inferred.
    cover=[p for y in (-.195,.204) for p in pc_rrect(-.249,.249,.022,.143,.009,.001,y)]
    mesh('5150 cover',cover,[tuple(range(24)),tuple(range(24,48))]+[(i,(i+1)%24,(i+1)%24+24,i+24) for i in range(24)],cream)
    box('5150 rear panel',(0,.202,.080),(.480,.006,.108),steel,.001)
    lip=pc_rrect(-.247,.247,.008,.141,.007,.002,-.2145)
    outer=pc_rrect(-.250,.250,.005,.144,.010,.005,-.2115)
    back=pc_rrect(-.250,.250,.005,.144,.010,.005,-.195)
    # Drive opening, boffy: the face ends at x -.0925 and .228 (the right post is
    # 22 mm, not the open side the model had), z .129 and .026; the gray inner
    # wall narrows 6-8 px to the drive faces. Corner radius about 4 mm.
    hole=pc_rrect(-.0925,.228,.026,.129,.004,.004,-.2145)
    tunnel=pc_rrect(-.0905,.2195,.0355,.1285,.002,.002,-.2128)
    pc_band('5150 front bezel rounded lip',lip,outer,cream)
    pc_band('5150 front bezel side',outer,back,cream)
    pc_band('5150 front bezel face',lip,hole,cream)
    pc_band('5150 drive opening wall',hole,tunnel,cream)
    # Step 039, measured on the near-frontal boffy photo (0.658 mm/px): the
    # badge centre sits 37 mm from the left edge, 45 mm below the top; 17 vent
    # slots at 7.9 mm pitch span x -.237..-.111, z .038..074.
    pc_plate('system IBM badge',(-.2135,-.215,.099),.026,.026,badge)
    for i in range(17):box('front vertical ventilation',(-.237+i*.0079,-.215,.056),(.0024,.001,.036),black,.0006)
    # Spot feedback 2026-12-22 (notes 120339, 120427, photo pcdual/boffy):
    # full-height 5.25-inch drives with a flat black face; a slot across the
    # middle with a lighter lip, white guides at the latch, a large vertical
    # door latch over the slot (raised head above, glossy flap below), the IBM
    # logo top left and a small red LED lower left. Face 152 x 92 mm.
    lip=mat('PC drive slot lip',(.045,.048,.048),.05,.42)
    gloss=mat('PC drive latch gloss black',(.004,.005,.005),.05,.22)
    # Step 031: the photos' drive faces read deep black, not charcoal; a matte
    # face with low specular keeps the sky reflection from graying it. The
    # embossed IBM logo reads mid-gray in both photos.
    face=mat('PC drive face deep black',(.0025,.003,.003),0,.62)
    face.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.18
    logo=mat('PC drive IBM logo gray',(.17,.18,.18),.05,.5)
    label=mat('PC drive latch label paper',(.72,.71,.64),0,.6);labelink=mat('PC drive latch label ink',(.02,.02,.02),0,.6)
    for drive,x in enumerate((-.014,.143)):
        d=str(drive)
        box('full height disk drive '+d,(x,-.206,.082),(.152,.014,.092),face,.001)
        # Step 039: the logo is embossed, standing about 1 mm proud of the face.
        pc_text('disk IBM logo '+d,'IBM',(x-.0655,-.2135,.1140),.0105,logo,.0005,'LEFT')
        box('disk slot lip '+d,(x,-.2138,.0880),(.140,.002,.0075),lip,.0005)
        box('disk horizontal insertion slot '+d,(x,-.2150,.0880),(.132,.001,.0022),black,0)
        for sx in (-1,1):box('disk slot white guide '+d,(x+sx*.0255,-.2152,.0882),(.0032,.001,.0032),WHITE,0)
        box('disk door latch head '+d,(x,-.2185,.1063),(.040,.011,.027),face,.0015)
        box('disk door latch flap '+d,(x,-.2165,.0745),(.037,.007,.037),gloss,.001)
        # Step 039: the rijcke photo shows a small white MADE IN SINGAPORE
        # label on each latch flap, just below the raised head.
        box('disk latch label '+d,(x,-.2201,.0770),(.030,.0006,.013),label,0)
        for line,z in (('MADE IN',.0800),('SINGAPORE',.0744)):pc_text('disk latch label text '+d,line,(x,-.2205,z),.0042,labelink)
        cyl('disk activity LED '+d,(x-.0426,-.2135,.0636),.0018,.002,RED,(0,-1,0),12)
    for x in (-.212,.212):
        for y in (-.165,.165):box('system rubber foot',(x,y,.005),(.038,.040,.010),RUBBER,.002)
    # Conservative rear detail: PSU grille and five expansion-slot covers.
    for i in range(9):box('PSU rear vent',(.120+i*.008,.206,.084),(.003,.001,.080),black,.0003)
    for i in range(5):box('rear expansion cover',(-.195+i*.021,.206,.082),(.015,.002,.087),CHROME,.0005)
    box('red side power switch',(.251,.113,.090),(.003,.026,.020),RED,.001)
    pc_own(g,start)
    # Step 039: with the rijcke camera fitted to the system unit, the 5151's
    # knobs, badge and bezel corners put it about 2 cm right of where it was
    # and slightly forward (fit x .004, y -.024); boffy also centres it about
    # 1 cm right of the unit's centre.
    pc_monitor('left APL monitor',(.008,-.020,.153),0,cream,black,badge)
    pc_monitor('right graphics monitor',(.505,.030,.008),-10,cream,black,badge)
    g=pc_group('detached PC keyboard');start=len(PARTS);cy=-.321
    profile('keyboard sloping case',-.245,.245,[(cy-.100,.009),(cy+.100,.009),(cy+.100,.062),(cy-.100,.026)],cream,.004)
    angle=math.radians(9)
    # Step 039: both photos show the Model F keys in a cream case with no black
    # bed between them; the bed is a slightly shaded cream.
    bed=mat('PC keyboard bed shaded cream',(.40,.385,.32),.02,.6)
    o=box('keyboard recessed bed',(-.012,cy+.006,.043),(.457,.124,.005),bed,.002);o.rotation_euler.x=angle
    for i,k in enumerate(json.loads((ROOT/'models/pcdual-keyboard.json').read_text())['keys']):pc_key(k,i,atlas,keycream,keygray,cy)
    pc_plate('keyboard IBM badge',(-.211,cy+.082,.061),.027,.026,badge,0)
    pc_own(g,start)
    g=pc_group('PC interconnect cables');start=len(PARTS)
    pc_cable('left monitor cable',[(-.017,.185,.20),(-.027,.29,.16),(-.10,.30,.04),(-.12,.21,.07)],.003,black)
    pc_cable('right monitor cable',[(.51,.23,.06),(.45,.29,.02),(.26,.30,.015),(.14,.207,.065)],.003,black)
    # A short visible coil beside the keyboard echoes the supplied photograph.
    points=[(-.225,cy+.10,.035),(-.263,-.195,.027)]
    points += [(-.272+.009*math.cos(i*.5),-.185+i*.0018,.020+.009*math.sin(i*.5)) for i in range(60)]
    points += [(-.245,.04,.025),(-.20,.207,.05)]
    pc_cable('keyboard coiled cable',points,.002,black);pc_own(g,start)
