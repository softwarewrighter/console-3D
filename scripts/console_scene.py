"""Shared Selectric construction appended to the Bpy.xtl-generated scene.

Only finish() adds cameras and lighting. Hardware is exported without a stage.
Dimensions below are provisional photograph proportions, in meters.
"""
import json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(out)
PARTS = []
FONT = None
font_candidates = [os.environ.get('CONSOLE_FONT', ''), '/usr/share/fonts/gnu-free/FreeSans.otf', '/System/Library/Fonts/Supplemental/Arial Unicode.ttf']
for font_path in font_candidates:
    if font_path and Path(font_path).is_file():
        FONT = bpy.data.fonts.load(font_path)
        break


def mat(name, rgb, metal=0, rough=.4, alpha=1):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, alpha)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    p.inputs['Alpha'].default_value = alpha
    if alpha < 1:
        m.surface_render_method = 'DITHERED'
        p.inputs['Transmission Weight'].default_value = 1
        p.inputs['IOR'].default_value = 1.46
    return m


GRAY = mat('1053 warm gray enamel', (.32, .34, .33), .2, .36)
CREAM = mat('2741 warm ivory enamel', (.65, .64, .54), .12, .37)
BLACK = mat('charcoal fascia', (.018, .022, .024), .1, .46)
KEY = mat('graphite keycaps', (.075, .085, .09), .05, .32)
RUBBER = mat('platen rubber', (.014, .017, .019), 0, .75)
BLUE = mat('1053 turquoise blue controls', (.015, .28, .46), .12, .29)
CHROME = mat('satin chrome', (.55, .6, .62), .85, .22)
WHITE = mat('ivory legends', (.88, .87, .78), 0, .45)
GLASS = mat('clear acrylic hood', (.94, .97, .98), 0, .06, .16)
RED = mat('power switch red base', (.44, .012, .012), 0, .4)


def register(o, material):
    o.data.materials.append(material)
    PARTS.append(o)
    return o


def edge(o, radius=.0015, segments=3):
    mod = o.modifiers.new('manufactured edge radii', 'BEVEL')
    mod.width = radius
    mod.segments = segments
    o.modifiers.new('weighted surface normals', 'WEIGHTED_NORMAL')
    return o


def box(name, loc, size, material, bevel=.0015):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    register(o, material)
    return edge(o, bevel) if bevel else o


def cyl(name, loc, radius, length, material, axis=(1, 0, 0), vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=length, location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    register(o, material)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return edge(o, .0005, 2)


def mesh(name, verts, faces, material, bevel=0):
    o = mesh_object(name, verts, faces)  # Bpy.xtl recalculates normals.
    register(o, material)
    return edge(o, bevel) if bevel else o


def tapered_profile(name, xs, yz, material, bevel=.002):
    """profile() whose x extent varies along y: xs(y) -> (x0, x1)."""
    n = len(yz)
    verts = [(xs(y)[0], y, z) for y, z in yz]+[(xs(y)[1], y, z) for y, z in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    return mesh(name, verts, faces, material, bevel)


def profile(name, x0, x1, yz, material, bevel=.002):
    n = len(yz)
    verts = [(x, y, z) for x in (x0, x1) for y, z in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    return mesh(name, verts, faces, material, bevel)


def text(name, body, loc, size, material=WHITE, rotation=(math.pi/2, 0, 0), align='CENTER'):
    data = bpy.data.curves.new(name, 'FONT')
    data.body = body
    if FONT:
        data.font = FONT
    data.align_x = align
    data.align_y = 'CENTER'
    data.size = size
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rotation
    register(o, material)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    return o


def rod(name, a, b, radius, material, vertices=48):
    a, b = Vector(a), Vector(b)
    return cyl(name, (a+b)/2, radius, (b-a).length, material, b-a,vertices)


def knob(name, x, y, z, material, agile=False):
    cyl(name+' hub', (x, y, z), .018, .026, BLACK)
    if agile:
        # One fluted wheel surface replaces forty overlapping rib cylinders.
        segments=160
        verts=[]
        for dx in (-.0065,.0065):
            for i in range(segments):
                angle=i*math.tau/segments
                r=.0291 if i%4 in (1,2) else .0275
                verts.append((x+dx,y+r*math.cos(angle),z+r*math.sin(angle)))
        faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
        faces += [(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
        mesh(name+' fluted wheel',verts,faces,material)
        return
    cyl(name+' wheel', (x, y, z), .029, .012, material)
    # Actual fluting around the rim rather than a smooth wheel.
    for i in range(40):
        angle = i*math.tau/40
        cyl(name+f' flute {i:02}', (x, y+.028*math.cos(angle), z+.028*math.sin(angle)), .0011, .013, material, vertices=8)


def mechanism(width, y, z, material, carrier_x=-.055, agile=False, carrier_y=None, knob_sides=(-1,1)):
    if carrier_y is None:carrier_y=y-.053
    span = width-.10
    box('mechanism dark well', (0, y-.015, z-.035), (span+.025, .14, .05), BLACK)
    cyl('rubber platen', (0, y+.025, z), .018, span, RUBBER)
    for side in (-1, 1):
        cyl(f'platen axle {side}', (side*(span/2+.015), y+.025, z), .005, .045, CHROME)
        if side in knob_sides:knob(f'platen knob {side}', side*(width/2+.003), y+.025, z, material,agile)
        box(f'paper bail bracket {side}', (side*(span/2-.005), y+.003, z+.013), (.008, .008, .041), CHROME)
    cyl('paper bail rod', (0, y-.004, z+.023), .002, span-.01, CHROME)
    for x in (-.145, 0, .145):
        cyl(f'paper bail roller {x}', (x, y-.004, z+.023), .006, .014, RUBBER)
    for offset in (-.002, -.025):
        cyl(f'carrier guide rail {offset}', (0, carrier_y+offset, z-.027), .0035, span-.015, CHROME)
    carrier_start=len(PARTS)
    box('type element carrier', (carrier_x, carrier_y-.007, z-.018), (.057, .043, .02), BLACK)
    element_start=len(PARTS)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(carrier_x, carrier_y, z+.002))
    ball = bpy.context.object
    ball.name = 'Selectric type element'
    ball.scale = (.016, .016, .015)
    register(ball, CHROME)
    cyl('type element cap', (carrier_x, carrier_y, z+.015), .009, .004, BLACK, (0, 0, 1))
    # Fine raised type blocks indicate the element, without inventing legible glyphs.
    for row in range(3):
        for col in range(20):
            a = col*math.tau/20
            r = .015*math.cos((row-1)*.4)
            o = box(f'type slug {row}-{col}', (carrier_x+r*math.cos(a), carrier_y+r*math.sin(a), z+(row-1)*.005), (.002, .002, .0025), BLACK, .0002)
            o.rotation_euler.z = a
    # Keep motion pivots independent of static batching. Rest geometry is
    # unchanged; tilt and spin share the element center, carrier translates X.
    carrier=bpy.data.objects.new('selectric_carrier',None)
    tilt=bpy.data.objects.new('selectric_tilt',None)
    spin=bpy.data.objects.new('selectric_spin',None)
    for node in (carrier,tilt,spin):bpy.context.collection.objects.link(node)
    carrier.location=(carrier_x,carrier_y,z+.002)
    tilt.parent=carrier;spin.parent=tilt
    bpy.context.view_layer.update()
    for index,o in enumerate(PARTS[carrier_start:],start=carrier_start):
        world=o.matrix_world.copy()
        o.parent=spin if index>=element_start else carrier
        o.matrix_world=world
    carrier['mechanism_role']='carrier';tilt['mechanism_role']='tilt';spin['mechanism_role']='spin'


def ruler(y, z, width=.43, front=True):
    box('carrier position scale', (0, y, z), (width, .003, .012), CHROME, .0006)
    for i in range(131):
        x = (i/130-.5)*(width-.008)
        height = .004 if i % 5 == 0 else .002
        box(f'position tick {i:03}', (x, y-.0018, z+.004-height/2), (.00035, .0003, height), BLACK, 0)
        if i % 5 == 0:
            text(f'position numeral {i:03}', str(i), (x, y-.0021, z-.002), .003, BLACK)


def badge(name, body, loc, material=GRAY):
    box(name+' plate', loc, (.099, .0015, .014), CHROME, .0007)
    x, y, z = loc
    box(name+' IBM field', (x-.034, y-.001, z), (.029, .001, .012), BLACK, 0)
    text(name+' IBM', 'IBM', (x-.034, y-.0017, z), .010)
    text(name+' model', body, (x+.015, y-.0017, z), .0047, BLACK)


def print_material(name, filename, transparent=False):
    m=mat(name,(1,1,1),0,.55)
    p=m.node_tree.nodes.get('Principled BSDF')
    tex=m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(ROOT/'textures'/filename));tex.image.pack()
    m.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])
    if transparent:
        m.node_tree.links.new(tex.outputs['Alpha'],p.inputs['Alpha'])
        m.surface_render_method='DITHERED'
    return m


def decal(name, verts, material):
    o=mesh(name,verts,[(0,1,2,3)],material)
    layer=o.data.uv_layers.new()
    uvs=[(0,0),(1,0),(1,1),(0,1)]
    # Bpy's normal recalculation may rotate a polygon's loop order.
    # Anchor UVs to vertex identity, not the current loop sequence.
    for loop in o.data.loops:layer.data[loop.index].uv=uvs[loop.vertex_index]
    return o


def printed_ruler(y,z,tilt,height=.020,dark=False,width=.43):
    from mathutils import Matrix
    k=width/.43
    o=box('carrier scale recessed surround',(0,y+.0008,z),(width+.008*k,.004,height+.003),BLACK,.0012)
    o.rotation_euler.x=tilt
    o=box('carrier scale metal frame',(0,y,z),(width,.003,height),BLACK if dark else CHROME,.0006)
    o.rotation_euler.x=tilt
    pivot=Vector((0,y,z));rotation=Matrix.Rotation(tilt,4,'X')
    h=height/2-.0008
    verts=[pivot+rotation@Vector((x*k,-.0018,dz)) for x,dz in [(-.213,-h),(.213,-h),(.213,h),(-.213,h)]]
    decal('carrier scale printed graduations',verts,print_material('white printed scale on black','1053-carrier-scale-dark.png') if dark
          else print_material('black printed scale on aluminum','1053-carrier-scale.png'))


def arrow_legend(name,x,y,z,tilt,direction=1,tab=False):
    from mathutils import Matrix
    rotation=Matrix.Rotation(tilt,4,'X')
    # A simple white outline arrow, faithful to the photographed control symbols.
    points=[(-.005,-.0012),(.001,-.0012),(.001,-.0038),(.006,0),(.001,.0038),(.001,.0012),(-.005,.0012)]
    verts=[Vector((x,y,z))+rotation@Vector((direction*u,0,v)) for u,v in points]
    mesh(name,verts,[tuple(range(len(verts)))],WHITE)
    if tab:
        o=box(name+' tab stop',(x+.008,y,z),(.0009,.0003,.009),WHITE,0);o.rotation_euler.x=tilt


def flat_badge(model,loc,tilt):
    from mathutils import Matrix
    box(model+' badge backing',loc,(.092,.014,.0008),CHROME,.0003).rotation_euler.x=tilt
    rotation=Matrix.Rotation(tilt,4,'X')
    verts=[Vector(loc)+rotation@Vector((x,y,.0006)) for x,y in [(-.046,-.007),(.046,-.007),(.046,.007),(-.046,.007)]]
    decal(model+' printed badge',verts,print_material(model+' printed model plate',model+'-badge.png'))


def build_1053(width, depth):
    # Feedback 20261228 ("the front should be flat", 1053/chm x574 y415): every
    # photo shows a vertical front, not the 12.2 deg slope once taken from the
    # generated reference GLB. chm's front-right corner edge leans 3 px over
    # 160 px (< 1.2 deg; a 12 deg slope would lean ~21 px); the Bletchley
    # eye-level side view and the CHM 3/4-left view agree. The front stays where
    # its top edge was, so the gray band in front of the hood stays ~25 mm
    # (chm-2022 centre band 26-36 mm). The fascia is flush with the gray ends
    # (it stood 4 mm proud), and all controls sit in the same vertical plane.
    tilt = 0
    FRONT, REAR = -.066, .153
    def front_y(z):
        return FRONT-.0015  # fascia face, 1.5 mm proud = its own edge radius
    BACK = FRONT+.0045  # the fascia's back face
    # Feedback 20261228 ("their should be a slight wave in the casing",
    # 1053/chm-2022 x115 y160, the rear top of the end casing): the ends are not
    # a flat-topped box. The top is flat from the front to ~21 mm ahead of the
    # platen knob axis (chm: departs at 17 mm, Bletchley: seam at 24 mm), then
    # rolls down convexly to the rear edge: 6.7 mm down 45 mm behind the start
    # (chm), 7 mm at 71 mm and 13 mm at the rear edge (Bletchley, against the
    # knob's 29 mm radius). The casing runs 67 mm behind the knob axis (chm
    # 2.3, Bletchley 2.3 knob radii), not 45 mm, and 151 mm ahead of it (chm
    # 5.2, Bletchley 4.9 radii), so the rear moves back 23 mm.
    ROLL, DROP = .064, .014
    def top_z(y):
        return .155 if y <= ROLL else .155-DROP*((y-ROLL)/(REAR-ROLL))**1.5
    def roll(y0, n):
        return [(y, top_z(y)) for y in (REAR-(REAR-y0)*i/n for i in range(n+1))]
    def smooth_roll(o):
        for p in o.data.polygons:
            if .3 < p.normal.z < .9999 and abs(p.normal.x) < .5:p.use_smooth = True
        return o
    yz = [(FRONT, .012), (REAR, .012)]+roll(ROLL, 12)+[(FRONT, .155)]
    # The lower chassis (Ibm1053.xtl envelope, y -.090..130) would stand 24 mm
    # in front of the flat front; keep it 2 mm inside the casing front and rear.
    chassis = bpy.data.objects.get('1053 lower chassis')
    if chassis:
        bpy.context.view_layer.update()
        inverse = chassis.matrix_world.inverted()
        for v in chassis.data.vertices:
            world = chassis.matrix_world@v.co
            world.y = FRONT+.002+(world.y+.090)/.220*(REAR-FRONT-.004)
            v.co = inverse@world
    cabinet=mat('1053 charcoal gray cabinet enamel',(.09,.105,.105),.18,.43)
    end_panel=mat('1053 light gray end panel enamel',(.40,.41,.40),.10,.45)
    top_paint=mat('1053 satin gray cover ledge',(.21,.23,.22),.20,.38)
    hood_material=mat('1053 lightly smoked clear acrylic',(.60,.66,.66),0,.10,.30)
    hood_material.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.90
    for side in (-1, 1):
        x0, x1 = sorted((side*.28, side*.235))
        o=smooth_roll(profile(f'1053 side enclosure {side}', x0, x1, yz, end_panel))
        o.data.materials.append(top_paint)
        for p in o.data.polygons:
            if p.normal.z>.4:p.material_index=1
    o=smooth_roll(profile('1053 rear enclosure', -.235, .235, [(.105, .012), (REAR, .012)]+roll(.105, 6), cabinet))
    o.data.materials.append(top_paint)
    for p in o.data.polygons:
        if p.normal.z>.4:p.material_index=1
    profile('1053 front cover ledge', -.235, .235, [(BACK, .147), (BACK, .155), (-.041, .155), (-.041, .147)], top_paint)
    # Fascia spans z .0115-.1555, from its face at front_y back 6 mm to BACK.
    panel = box('1131 console fascia', (0, front_y(0)+.003, .0835), (.552, .006, .144), BLACK, .0015)
    # Console switches: explicit states, resting downward as in the reference.
    for bit in range(16):
        x = -.143+bit*.024
        y = front_y(.116)
        # Feedback 2026-12-22 (with "make button rectangle"): the photos show
        # small toggles with white rectangular tips, not round chrome heads.
        cyl(f'data bit {bit:02} bezel', (x, y, .116), .0030, .002, CHROME, (0, -math.cos(tilt), -math.sin(tilt)),vertices=16)
        rod(f'data bit {bit:02} lever', (x, y-.001, .116), (x, y-.008, .110), .0011, CHROME,12)
        box(f'data bit {bit:02} ivory tip', (x, y-.009, .1085), (.0042, .004, .0062), WHITE, .0006)
    printmat=print_material('1053 white printed switch legends','1053-fascia-print.png',True)
    decal('1053 printed bit numbers and nibble dividers',[(x,front_y(z)-.0005,z) for x,z in [(-.276,.012),(.276,.012),(.276,.155),(-.276,.155)]],printmat)
    # Spot-the-differences feedback 2026-12-22 ("make button rectangle"): the
    # photo's tab set/clear button is a small plain blue rectangular cap that
    # stands straight out of the black panel at about the ruler's height, with
    # no chrome surround and no legend.
    o=box('tab set clear bezel', (-.242, front_y(.090), .090), (.016, .004, .019), BLACK, .001);o.rotation_euler.x=tilt
    o=box('blue tab set clear control', (-.242, front_y(.090)-.007, .090), (.012, .012, .016), BLUE, .0012);o.rotation_euler.x=tilt
    # Feedback 2026-12-22 ("fix more differences"): both photos show a dark
    # scale with white marks, light gray end panels and labelled keys.
    printed_ruler(front_y(.085),.085,tilt,dark=True)
    labels=print_material('1053 white key labels','1053-key-labels.png',True)
    o=box('1053 three-key recessed bezel',(0,front_y(.035)-.001,.035),(.094,.005,.028),BLACK,.0015);o.rotation_euler.x=tilt
    for name, x, glyph in [('tab', -.029, '⇥'), ('space', 0, '→'), ('return', .029, '←')]:
        o=box('1053 '+name+' key', (x, front_y(.035)-.006, .035), (.027, .018, .022), BLUE, .002);o.rotation_euler.x=tilt
        from mathutils import Matrix
        rotation=Matrix.Rotation(tilt,4,'X');cell={'tab':0,'space':1,'return':2}[name]
        centre=Vector((x,front_y(.035)-.0153,.035))
        verts=[centre+rotation@Vector((u,0,v)) for u,v in [(-.0115,-.0058),(.0115,-.0058),(.0115,.0058),(-.0115,.0058)]]
        o=decal(name+' key legend',verts,labels)
        uv=[(cell/3,.27),((cell+1)/3,.27),((cell+1)/3,.73),(cell/3,.73)]
        for loop in o.data.loops:o.data.uv_layers.active.data[loop.index].uv=uv[loop.vertex_index]
    mechanism(width, .060, .132, BLUE,agile=True)
    # A thin, hollow formed hood with a front slope and rear paper deflector.
    cover_start = len(PARTS)
    surface = [(-.041, .157), (-.010, .177), (.093, .177), (.116, .198)]
    for j, ((y0, z0), (y1, z1)) in enumerate(zip(surface, surface[1:])):
        o = mesh(f'acrylic hood panel {j}', [(-.233, y0, z0), (.233, y0, z0), (.233, y1, z1), (-.233, y1, z1)], [(0, 1, 2, 3)], hood_material)
        solid = o.modifiers.new('acrylic thickness 2mm', 'SOLIDIFY'); solid.thickness = .002
    for side in (-1, 1):
        mesh(f'acrylic hood end {side}', [(side*.233, y, z) for y, z in surface[:3]]+[(side*.233, .093, .157)], [(0, 1, 2, 3)], hood_material)
    rod('acrylic hood front trim', (-.235, -.041, .157), (.235, -.041, .157), .0015, CHROME)
    for o in PARTS[cover_start:]:
        o['assembly'] = 'removable printer hood'
    box('central cover handle', (0, -.069, .153), (.063, .008, .004), CHROME)
    box('1131 installation badge', (0,-.052,.156), (.065,.008,.0006), CHROME, .0003)
    text('1131 installation badge print','IBM   1131',(0,-.052,.1564),.005,BLACK,(0,0,0))


def keycap(name, label, x, y, width=.017, depth=.019, atlas=None, shell_material=KEY, z=None):
    # Tapered, slightly dished cap: a bevel around two stacked profiles.
    # z is the cap's base; by default the 1053/5471 deck under it.
    if z is None: z = .035+(y+.20)*.12
    verts = [(x+dx*w/2, y+dy*d/2, z+h) for w,d,h in [(width,depth,0),(width*.86,depth*.86,.011)] for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    o = mesh(name, verts, [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], shell_material, .0018)
    o['keycap']=True
    if label and atlas is not None:
        index,material=atlas
        points=[(v[0],v[1],v[2]+.00025) for v in verts[4:]]
        printing=decal(name+' legend',points,material)
        col,row=index%8,index//8
        uv=[(col/8,1-(row+1)/8),((col+1)/8,1-(row+1)/8),((col+1)/8,1-row/8),(col/8,1-row/8)]
        for loop in printing.data.loops:printing.data.uv_layers.active.data[loop.index].uv=uv[loop.vertex_index]
    elif label:
        text(name+' legend', label, (x, y, z+.0125), .0055, WHITE, (0, 0, 0))
    return o


def build_2741(width, depth):
    # True scale (step 056, feedback 20261223-095137: "the photo shows a taller unit";
    # "cover edge goes from the knob to the position indicator"). Sources:
    #  - IBM A27-3002-0 p15: overall height 36 1/2 in on a 29 in desk top, so the cover
    #    top stands 7 1/2 in (190.5 mm) above the desk; V&A M.225-2007 gives a Selectric I
    #    19 cm high and 37.5 cm deep.
    #  - Photo fit (scripts/landmark_fit/2741/fit.py) of the Commons original of the
    #    front photo: iPhone 6 Plus, focal known; metric scale from the 0..130 position
    #    scale at 10 cpi (13 in writing line, A27-3002-0 p6) and the 0.75 in key pitch.
    #    Body 0.500 m wide; base front, deck, keys, scale, knee and top heights below.
    #  - S225-1726-7 Fig. 3-359: spacebar top about 1 1/2 in above the bottom cover.
    # width/depth from Ibm2741.xtl give the dark base pan; the shell is derived from it.
    W=width/2-.003                       # cream body half-width (pan overhangs 3 mm)
    F,B=-depth/2+.0275+.003,depth/2+.0275-.003  # body front and rear (pan centred at y .0275)
    PZ,TZ=.022,.1905                     # pan top; cover top (IBM 7 1/2 in)
    SY,SZ=-.035,.115                     # position scale: its face plane and height
    def deck(y):                         # keyboard deck: 45 mm at the front edge, rising 0.39
        return .045+(y-F)*.39            # (21 deg; key rows 0 and 3 tops at 93 and 69 mm)
    TK=math.atan(.39)
    # Cover side edge, one polyline seen from the front (photo landmarks, fit rays): it
    # leaves the cheek beside the knob at S, runs forward and inward down the cheek's
    # sloping top to the knee K at the top of the front band, then down the band to the
    # scale's end E. Inboard of it is the top cover; outboard, the cheek.
    S,K,E=(W-.008,.060,TZ),(.207,SY-.002,.158),(.200,SY-.003,deck(SY-.003))
    def seam_x(y):
        if y>=S[1]:return S[0]
        if y>=K[1]:return K[0]+(S[0]-K[0])*(y-K[1])/(S[1]-K[1])
        return E[0]+(K[0]-E[0])*max(0,(y-E[1]))/(K[1]-E[1])
    OY0,OY1,OX=.002,.115,.196            # carriage opening at the top: front, rear, half-width
    # Lower body: full width, the deck plane up to the cover's front band and level
    # behind it at the band's foot (LZ). Cheeks and rear cover stand on LZ, sharing
    # edges, not faces: coplanar overlaps render as dark bands in Cycles, and n-gon
    # caps must stay convex.
    LZ=deck(SY)
    profile('2741 lower body',-W,W,[(F,PZ-.002),(B,PZ-.002),(B,LZ),(SY,LZ),(F,deck(F)),(F,PZ+.012)],CREAM,.008)
    # Upper shell: one profile across the whole width, as photographed: the band above the
    # scale up to the knee, the sloped nameplate face, the flat top and the rear lid. The
    # cheeks and the top cover are the same surface; the cover's side edge is a parting
    # line on it (below). Side strips outside the carriage opening, front and rear pieces
    # between them (convex caps; inner caps meet only inside the shell).
    upper=[(SY-.001,deck(SY-.001)+.002),(K[1],K[2]),(OY0,TZ),(.164,TZ),(B-.025,TZ-.001),(B-.008,TZ-.010),(B,TZ-.030),(B,LZ),(SY+.001,LZ)]
    # Step 060 (feedback 20261228-141945 "get rid of vertical line", 20270102-100707 "there
    # is only one seam, at an angle"): the shell was three beveled pieces, and the joins of
    # the front band with the side strips at x = +-OX drew a vertical groove from the
    # opening's front corners down the band to the scale. The photo (and every Selectric
    # reference) shows the band and nameplate face as one surface whose only line is the
    # angled cover edge. So the shell is one solid, the carriage opening cut out of it
    # (same walls as before: the inner sides at +-OX, the rear at OY1 and the front wall
    # sloping from 12 mm behind the face top at TZ to y -.012 at deck height), then beveled.
    shell=profile('2741 upper shell',-W,W,upper,CREAM,0)
    P0,A0=(OY0+.012,TZ),(-.012,deck(-.012))
    at=lambda z:P0[0]+(A0[0]-P0[0])*(z-P0[1])/(A0[1]-P0[1])  # the front wall's plane
    cut=profile('2741 carriage opening cutter',-OX,OX,[(at(LZ-.005),LZ-.005),(at(TZ+.01),TZ+.01),(OY1,TZ+.01),(OY1,LZ-.005)],CREAM,0)
    PARTS.remove(cut)
    b=shell.modifiers.new('carriage opening','BOOLEAN');b.operation='DIFFERENCE';b.object=cut;b.solver='EXACT'
    with bpy.context.temp_override(object=shell,active_object=shell,selected_objects=[shell]):
        bpy.ops.object.modifier_apply(modifier=b.name)
    bpy.data.objects.remove(cut)
    import bmesh  # merge the cut's coplanar slivers, so the bevel and normals see clean faces
    bm=bmesh.new();bm.from_mesh(shell.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    bmesh.ops.dissolve_limit(bm,angle_limit=math.radians(.5),verts=bm.verts,edges=bm.edges)
    bm.to_mesh(shell.data);bm.free()
    edge(shell,.006)
    box('2741 rear lid seam',(0,.164,TZ+.0002),(2*W-.012,.0012,.0006),BLACK,0)
    # The cover's side edge (feedback 095137: "from the knob to the position indicator"):
    # a parting line from beside the knob across the top, down the nameplate face to the
    # knee and down the band to the scale's end; 1.5 mm wide, 0.4 mm proud of the shell.
    face=Vector((0,OY0-K[1],TZ-K[2])).normalized();fn=Vector((0,-face.z,face.y))
    T=(seam_x(OY0),OY0,TZ)
    segments=[((W-.002,S[1]+.006,TZ),S,Vector((0,0,1))),(S,T,Vector((0,0,1))),(T,K,fn),(K,(E[0],SY-.001,SZ+.0045),Vector((0,-1,0)))]
    verts,faces=[],[]
    for sx in (-1,1):
        for a_,b_,n in segments:
            a_=Vector((sx*a_[0],a_[1],a_[2]));b_=Vector((sx*b_[0],b_[1],b_[2]))
            d=(b_-a_).normalized();w=n.cross(d).normalized()*.00075;o=n*.0004
            i=len(verts);verts+=[a_-w+o,a_+w+o,b_+w+o,b_-w+o];faces.append((i,i+1,i+2,i+3))
    mesh('2741 cover side edge parting line',[tuple(v) for v in verts],faces,BLACK)
    # Keyboard: the measured layout at the Selectric pitch (KS = 19.05/23 mm), rows 0..3
    # where the photo fit puts them (row 0 at y -.065).
    # Rows at the Selectric's 19.05 mm too (KSY; the measured layout had 24.5 mm).
    KS,KSY,KX,KY,KDY=19.05/23,19.05/24.5,.0066,-.1075,.0141
    def kxy(x,y):return KX-.0055+(x-KX)*KS,KY+(y-KY)*KSY+KDY  # 5.5 mm left, as photographed
    x,y=kxy(.0066,-.1075);o=box('2741 keyboard well',(x,y,deck(y)-.0016),(.333*KS,.102*KSY,.008),BLACK,.004);o.rotation_euler.x=TK
    x,y=kxy(.0046,-.1695);o=box('2741 space bar slot',(x,y,deck(y)-.00116),(.209*KS,.025*KSY,.007),BLACK,.002);o.rotation_euler.x=TK
    for name,x,y,w,d in [('left margin',-.1783,-.071,.023,.027),('index',-.1794,-.120,.022,.064),
                         ('attention',.1872,-.071,.025,.027),('power rocker',.1863,-.120,.023,.064)]:
        x,y=kxy(x,y)
        o=box(f'2741 {name} key slot',(x,y,deck(y)+.0005),(w*KS,d*KSY,.006),BLACK,.002);o.rotation_euler.x=TK
    # Platen axis 12 mm under the cover top, on the knobs' photo rays; opening .002...115.
    PY,PLZ=.078,.178
    mechanism(.50,PY-.025,PLZ,CHROME,-.05,agile=True,carrier_y=.040,knob_sides=())
    # The shared dark well reaches 70 mm ahead of the platen; here its front-top edge
    # would break through the nameplate face, so it starts 10 mm further back.
    well=bpy.data.objects['mechanism dark well'];well.scale.y*=.12/.14;well.location.y+=.01
    # Paper bail (step 058, "I can no longer see what the print head is printing"). The
    # shared bail floats 11 mm ahead of the platen, so from the front its rod and centre
    # roller sit over the print line. On the Selectric (commons-selectric-kozlenko) the
    # bail rides on the paper near the top of the platen, well above the typing line, and
    # its rollers slide along the rod; an operator sets them out at the margins. Here the
    # rod and rollers rest on the paper at 65 deg up the platen (about 4 1/2 lines above
    # the strike line); the left roller is over the left pin strip, the right one between
    # column 131 and the right strip, clear of every typed column. The arms reach the rod
    # from the platen axle, outboard of the platen ends.
    BA,BR=math.radians(65),.0185+.0002+.006
    by,bz=PY-BR*math.cos(BA),PLZ+BR*math.sin(BA)
    for o in [o for o in PARTS if o.name.startswith('paper bail')]:
        PARTS.remove(o);bpy.data.objects.remove(o)
    cyl('paper bail rod',(0,by,bz),.002,.410,CHROME)
    for x in (-.1756,.1760):
        cyl(f'paper bail roller {x}',(x,by,bz),.006,.014,RUBBER)
    for side in (-1,1):
        rod(f'paper bail arm {side}',(side*.205,PY,PLZ),(side*.205,by,bz),.0025,CHROME,12)
    for side in (-1, 1):  # the knobs stand just outside the body, beside the cheek tops
        knob(f'platen knob {side}', side*(W+.022), PY, PLZ, CHROME, True)
    atlas=print_material('2741 printed APL keyboard legends','2741-apl-keyboard.png',True)
    keys=json.loads((ROOT/'models/2741-keyboard.json').read_text())['keys']
    key_material=mat('2741 graphite key plastic',(.025,.030,.033),.05,.4)
    for index,key in enumerate(keys):
        x,y=kxy(key['x'],key['y'])
        keycap(key['name'],key['legend'],x,y,key['width']*KS,key['depth']*KSY,(index,atlas),key_material,z=deck(y))
    # The scale strip: 0..130 at 10 cpi is 330 mm; the strip runs 398 mm, seam end to seam end.
    printed_ruler(SY-.0025,SZ,-.17,height=.007,width=2*E[0]-.004)
    tilt=math.atan2(TZ-K[2],OY0-K[1])
    t=.43  # nameplate 43% of the way down the face, as photographed
    flat_badge('2741',(0,OY0+(K[1]-OY0)*t-.0009*math.sin(tilt),TZ+(K[2]-TZ)*t+.0009*math.cos(tilt)),tilt)
    for side in (-1, 1):  # rear-lid control slots (multiple-copy and line-space levers)
        box(f'2741 top control slot {side}',(side*.20,.188,TZ-.0010),(.009,.026,.001),BLACK,.001)
        box(f'2741 top control lever {side}',(side*.20,.189,TZ+.003),(.004,.013,.008),CHROME,.0006)
    # Loaded continuous form for sw-apl to print on (step 057, "prints on the holes in the
    # margin"). The 2741 takes forms up to 15 1/2 in with a 13 in writing line (A27-3002-0
    # p6). Its left pin-feed strip (1/2 in) must lie left of column 1 (scale 0, carrier at
    # mechanism.json left_x_m), the first character just right of the holes; a 15 1/2 in
    # form placed so would end at x +.212, past the platen (+.200) and the carriage opening
    # (+.196). So the sheet is the widest standard form that fits: 14 7/8 in (377.8 mm).
    # Its cross-section wraps the platen front from 50 deg below the strike line, leaves the
    # platen at 70 deg and rises back over the rear cover. UVs: u across left to right,
    # v up the sheet in the feed direction; extras give sw-apl the printable area.
    paper=mat('loaded cream paper',(.82,.81,.74),0,.85)
    IN,PITCH,LINE=.0254,.00254,.0254/6
    FORM,STRIP=14.875*IN,.5*IN
    COL1=-130*PITCH/2                          # mechanism.json left_x_m: column 1 strike point
    XL=COL1-PITCH/2-.0029-STRIP                # 2.9 mm of paper between the holes and column 1's cell
    XR=XL+FORM
    PR=.0185                                   # paper radius on the 18 mm platen
    section=[(PY-PR*math.cos(math.radians(a)),PLZ+PR*math.sin(math.radians(a))) for a in range(-50,71,10)]
    for i in range(1,9):                       # tangent off the platen, steepening to 60 deg
        a=math.radians(20+5*i);y,z=section[-1]
        section.append((y+.014*math.cos(a),z+.014*math.sin(a)))
    arc=[0.]
    for (y0,z0),(y1,z1) in zip(section,section[1:]):arc.append(arc[-1]+math.hypot(y1-y0,z1-z0))
    L=arc[-1]
    verts=[]
    for y,z in section:verts.extend([(XL,y,z),(XR,y,z)])
    n=len(section)
    sheet=mesh('2741 loaded paper sheet',verts,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(n-1)],paper)
    uv=sheet.data.uv_layers.new(name='UVMap')
    for poly in sheet.data.polygons:
        for li in poly.loop_indices:
            vi=sheet.data.loops[li].vertex_index
            uv.data[li].uv=(vi%2,1-arc[vi//2]/L)  # glTF stores 1-v: exported v = arc/L, up the sheet
    solid=sheet.modifiers.new('paper thickness','SOLIDIFY');solid.thickness=.00018
    strike=arc[5]+PR*math.asin(.002/PR)  # arc[5] is the platen front; the element centre is 2 mm above the axis
    u=lambda x:(x-XL)/FORM
    sheet['print_area_uv']=[round(u(XL+STRIP),5),0.0,round(u(XR-STRIP),5),1.0]
    sheet['pin_strip_in']=.5
    sheet['form_width_in']=14.875
    sheet['pitch_cpi']=10
    sheet['line_pitch_lpi']=6
    sheet['column1_u']=round(u(COL1),5)
    sheet['column_step_u']=round(PITCH/FORM,6)
    sheet['columns']=131
    sheet['print_line_v']=round(strike/L,5)
    sheet['line_step_v']=round(LINE/L,6)
    sheet['sheet_length_m']=round(L,5)
    sheet['uv_note']='u to the right, v up the sheet (feed direction), as stored in TEXCOORD_0 (v=0 at the lower edge of the sheet, under the platen; v=1 at its top edge); a Three.js CanvasTexture with its default flipY=true draws upright. Column c (1-based) is centred at column1_u+(c-1)*column_step_u; the current print line is at print_line_v, earlier lines at +k*line_step_v. Pin-feed strips: u < print_area_uv[0] and u > print_area_uv[2].'
    # Spot-the-differences feedback 2026-12-22 ("remove paper"): the photo shows
    # the bare platen. The sheet stays a named node for viewers that print on
    # it (sw-apl) but is hidden by default: glTF extras {"hidden": true}, which
    # every viewer here honours; it is also left out of the AO bake.
    sheet['hidden']=True
    for x in (-1,1):
        for y in (F+.04,B-.04):
            cyl(f'2741 rubber foot {x} {y:.3f}', (x*(W-.04),y,.0035), .012,.007,RUBBER,(0,0,1))


def build_5471(width,depth):
    """System/3 case and keyboard, with shared Selectric construction helpers.

    Clean lower body follows the user's correction, not the reference's skirt.
    Control identities/layout follow GA21-9103-1 Figures 8-1 and 8-2.
    """
    paint=mat('5471 light gray enamel',(.59,.61,.57),.12,.40)
    cap=mat('5471 dark key plastic',(.024,.028,.03),0,.40)
    yz=[(-.23,.010),(.23,.010),(.23,.117),(.22,.140),(.20,.153),(.015,.153),(-.060,.095),(-.085,.055),(-.23,.034)]
    for side in (-1,1):
        x0,x1=sorted((side*.27,side*.25))
        profile(f'5471 outer cheek {side}',x0,x1,yz,paint,.008)
    profile('5471 rear enclosure',-.25,.25,[(.19,.01),(.23,.01),(.23,.117),(.22,.14),(.20,.153),(.19,.153)],paint,.008)
    profile('5471 keyboard deck',-.25,.25,[(-.23,.014),(-.075,.014),(-.075,.056),(-.23,.034)],paint,.009)
    box('5471 rounded front edge',(0,-.216,.027),(.530,.028,.032),paint,.012)
    profile('5471 front printer housing',-.25,.25,[(-.085,.055),(-.060,.095),(.015,.153),(.042,.153),(-.040,.091)],paint,.007)
    o=box('5471 keyboard well',(-.017,-.141,.041),(.356,.118,.007),BLACK,.004);o.rotation_euler.x=.12
    atlas=print_material('5471 keyboard printed legends','5471-keyboard.png',True)
    keys=json.loads((ROOT/'models/5471-keyboard.json').read_text())['keys']
    for index,key in enumerate(keys):
        keycap(key['name'],key['legend'],key['x'],key['y'],key['width'],key['depth'],(index,atlas),cap)
    # Separate status windows, not extra keyboard keys.
    from mathutils import Matrix
    rotation=Matrix.Rotation(.12,4,'X')
    center=Vector((.218,-.126,.052))
    box('5471 right indicator bezel',center,(.026,.103,.004),BLACK,.002).rotation_euler.x=.12
    verts=[center+rotation@Vector((x,y,.0025)) for x,y in [(-.012,-.05),(.012,-.05),(.012,.05),(-.012,.05)]]
    decal('5471 PROCEED and REQUEST PENDING',verts,print_material('5471 printed status legends','5471-indicators.png'))
    mechanism(width,.105,.145,CHROME,-.05,agile=True,carrier_y=.095,knob_sides=(1,))
    # Slanted dark carrier scale band, characteristic of this console.
    tilt=-math.atan2(.075,.058);rotation=Matrix.Rotation(tilt,4,'X')
    center=Vector((0,-.049,.106))
    o=box('5471 front carrier scale recess',center,(.435,.004,.039),BLACK,.002);o.rotation_euler.x=tilt
    verts=[center+rotation@Vector((x,-.0022,z)) for x,z in [(-.214,-.017),(.214,-.017),(.214,.017),(-.214,.017)]]
    decal('5471 carrier scale print',verts,print_material('5471 black scale legends','5471-front-scale.png'))
    # Thin transparent paper guide, supported by the IBM illustration. Avoid
    # copying the dense reconstruction's opaque/globby version of this surface.
    guide=mat('5471 clear paper deflector',(.78,.83,.82),0,.08,.26)
    guide.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.95
    surface=[(.055,.158),(.12,.177),(.175,.223),(.216,.227)]
    for j,((y0,z0),(y1,z1)) in enumerate(zip(surface,surface[1:])):
        o=mesh(f'5471 paper deflector panel {j}',[(-.222,y0,z0),(.222,y0,z0),(.222,y1,z1),(-.222,y1,z1)],[(0,1,2,3)],guide)
        o.modifiers.new('deflector thickness','SOLIDIFY').thickness=.0015
    for side in (-1,1):
        box(f'5471 paper guide end clip {side}',(side*.225,.128,.18),(.008,.018,.012),CHROME,.001)
        box(f'5471 upper control slot {side}',(side*.236,.195,.154),(.009,.024,.001),BLACK,.0008)
        box(f'5471 upper control lever {side}',(side*.236,.195,.158),(.004,.015,.008),BLACK,.0008)
    flat_badge('5471',(.180,.004,.146),math.atan2(.058,.075))
    for x in (-.22,.22):
        for y in (-.18,.18):cyl(f'5471 foot {x} {y}',(x,y,.004),.014,.008,RUBBER,(0,0,1))


def compact_1053(root):
    """Batch static geometry; preserve individual functional controls as nodes."""
    import re
    from collections import defaultdict
    groups=defaultdict(list)
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    deps=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        # Evaluate bevels/normals before joining so one modifier does not change
        # another component's surface or dimensional frame.
        # Sub-millimeter bevels on type slugs and thin rods cost many triangles
        # without changing their visible outline. Keep shell/key edge radii.
        for modifier in list(o.modifiers):
            if modifier.type=='BEVEL':
                if sorted(o.dimensions)[1]<.015:
                    o.modifiers.remove(modifier)
                else:
                    modifier.segments=1 if o.get('keycap') else min(modifier.segments,2)
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        evaluated=bpy.data.meshes.new_from_object(o.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        o.modifiers.clear();o.data=evaluated
        match=re.match(r'data bit (\d\d)',o.name)
        if o.parent and o.parent.name=='selectric_spin':
            key='type element assembly'
        elif o.parent and o.parent.name=='selectric_carrier':
            key='moving carrier assembly'
        elif match:
            key='data bit '+match.group(1)+' actuator'
        elif o.get('assembly')=='removable printer hood':
            key='removable acrylic hood'
        elif o.get('hidden'):
            key=o.name
        elif o.name.startswith('platen knob '):
            key=' '.join(o.name.split()[:3])
        elif any(token in o.name for token in ('space key','tab key','return key')):
            key=next(token+' control' for token in ('space','tab','return') if token in o.name)
        elif o.name.startswith('TAB control') or o.name.startswith('blue tab set'):
            key='tab set clear control'
        else:
            key='static '+o.data.materials[0].name
        groups[(key,o.parent.name if o.parent else '')].append(o)
    for (key,_),parts in groups.items():
        parent=parts[0].parent
        names=[o.name for o in parts]
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts:o.select_set(True)
        bpy.context.view_layer.objects.active=parts[0]
        if len(parts)>1:bpy.ops.object.join()
        o=bpy.context.view_layer.objects.active;o.name=key;o.parent=parent
        o['semantic_parts']=json.dumps(names)
    return len(objects)


def use_device(scene):
    """Point Cycles at BLENDER_DEVICE; return the device name."""
    device = os.environ.get('BLENDER_DEVICE', 'CPU')
    if device != 'CPU':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = device
        prefs.get_devices()
        assert any(d.type == device for d in prefs.devices), 'Requested GPU unavailable'
        for d in prefs.devices:
            d.use = d.type == device
        scene.cycles.device = 'GPU'
    return device


def gltf_output_group():
    """The node group whose Occlusion input Blender's glTF exporter writes."""
    group = bpy.data.node_groups.get('glTF Material Output')
    if group is None:
        group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        group.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return group


AO_UV = 'ambient occlusion'


def material_areas(hardware):
    """Surface area in square meters per material name, in world scale."""
    areas = {}
    for o in hardware:
        s = o.matrix_world.to_scale()
        factor = abs(s.x*s.y*s.z) ** (2/3)
        for p in o.data.polygons:
            if p.material_index < len(o.material_slots) and o.material_slots[p.material_index].material:
                name = o.material_slots[p.material_index].material.name
                areas[name] = areas.get(name, 0) + p.area*factor
    return areas


def is_clear(m):
    p = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    return bool(p) and (p.inputs['Alpha'].default_value < 1 or p.inputs['Transmission Weight'].default_value >= .5)


def ao_uv_layout(hardware):
    """Lowest and highest AO UV coordinate, and the share of the image covered."""
    low, high, area = 1, 0, 0
    for o in hardware:
        d = o.data.uv_layers[AO_UV].data
        for p in o.data.polygons:
            pts = [d[i].uv for i in p.loop_indices]
            area += abs(sum(pts[i].x*pts[i-1].y - pts[i-1].x*pts[i].y for i in range(len(pts))))/2
            for q in pts:
                low, high = min(low, q.x, q.y), max(high, q.x, q.y)
    return low, high, area


def bake_ao(stem, hardware, bounds):
    """Bake ambient occlusion into one shared atlas, exported as glTF occlusion.

    Every mesh gets a second, non-overlapping UV set packed into one image.
    Static parts are baked with the moving carrier hidden, so no occlusion is
    left behind where it travels; the carrier is then baked with everything
    present. Clear parts (hoods, deflectors) are hidden throughout: they neither
    shade what is behind them nor get occlusion. Small printed overlays (key
    legends, badges, scales) get none either: their islands are a few texels
    wide and their own AO darkens the print; the surface beneath carries it.
    Large printed surfaces (a board's artwork, a screen) keep theirs. A
    temporary ground plane darkens the base where it meets the desk. Reach and
    atlas size follow the model's size. The image only feeds glTF's
    occlusionTexture: Cycles renders ignore it.
    """
    extent = max(b-a for a, b in bounds)
    size = int(os.environ.get('AO_SIZE', '2048' if extent > 1.2 else '1024'))
    samples = int(os.environ.get('AO_SAMPLES', '512'))
    distance = float(os.environ.get('AO_DISTANCE', str(round(.105*extent, 4))))
    decal_share = float(os.environ.get('AO_DECAL_SHARE', '.02'))
    scene = bpy.context.scene
    materials = {s.material for o in hardware for s in o.material_slots if s.material}
    areas = material_areas(hardware)
    total = sum(areas.values()) or 1
    clear = sorted(m.name for m in materials if is_clear(m))
    decals = sorted(m.name for m in materials if m.name not in clear
                    and any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes) and areas.get(m.name, 0) < decal_share*total)
    carrier = bpy.data.objects.get('selectric_carrier')
    hidden = [o for o in hardware if o.get('hidden') or (o.material_slots and all(s.material and s.material.name in clear for s in o.material_slots))]
    moving = [o for o in hardware if carrier and o in carrier.children_recursive and o not in hidden]
    static = [o for o in hardware if o not in moving and o not in hidden]
    for o in hardware:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers.active = o.data.uv_layers.new(name=AO_UV)
    bpy.ops.object.select_all(action='DESELECT')
    for o in hardware:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hardware[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=12/size)
    bpy.ops.object.mode_set(mode='OBJECT')
    # On some scenes pack_islands collapses every island and pushes them past
    # the image (seen on the TRS-80, dual PC and COR24); the bake then writes
    # almost nothing. Fall back to Smart Project's own spacing, which stays in
    # bounds, and refuse an atlas that is still broken.
    packing, (low, high, coverage) = 'pack_islands', ao_uv_layout(hardware)
    if low < -.001 or high > 1.001 or coverage < .3:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002, area_weight=0, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        packing, (low, high, coverage) = 'smart_project margin (pack_islands left islands outside the image)', ao_uv_layout(hardware)
    assert low >= -.001 and high <= 1.001 and coverage >= .3, f'AO atlas unusable: UV range {low:.3f}..{high:.3f}, coverage {coverage:.2f}'
    image = bpy.data.images.new(stem+' ambient occlusion', size, size, alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    group = gltf_output_group()
    for m in materials:
        nodes, links = m.node_tree.nodes, m.node_tree.links
        # Every material gets the atlas as its active bake target (never its
        # own artwork); only those that keep occlusion connect it to the export.
        uv = nodes.new('ShaderNodeUVMap'); uv.uv_map = AO_UV
        tex = nodes.new('ShaderNodeTexImage'); tex.image = image; tex.name = 'baked ambient occlusion'
        links.new(uv.outputs['UV'], tex.inputs['Vector'])
        nodes.active = tex
        if m.name in decals or m.name in clear:
            continue
        split = nodes.new('ShaderNodeSeparateColor')
        out = nodes.new('ShaderNodeGroup'); out.node_tree = group
        links.new(tex.outputs['Color'], split.inputs['Color'])
        links.new(split.outputs['Red'], out.inputs['Occlusion'])
    ground = box('ambient occlusion ground', (0, 0, bounds[2][0]-.01), (max(4, 4*extent), max(4, 4*extent), .02), mat('ao ground', (.5, .5, .5)), 0)
    PARTS.remove(ground)
    scene.world = scene.world or bpy.data.worlds.new('ambient occlusion bake')
    scene.world.light_settings.distance = distance
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    use_device(scene)
    for o in hidden:
        o.hide_render = True
    # A mesh that mixes clear and opaque faces (a hood with its hinges) bakes
    # from a copy without the clear faces, so they shade nothing; the AO UVs
    # of the opaque faces are the same in the copy.
    import bmesh
    swapped = []
    for o in static + moving:
        slots = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name in clear]
        if not slots:
            continue
        copy = o.data.copy()
        bm = bmesh.new(); bm.from_mesh(copy)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in slots], context='FACES')
        bm.to_mesh(copy); bm.free()
        swapped.append((o, o.data)); o.data = copy
    for group_, clear_image in ((static, True), (moving, False)):
        if not group_:
            continue
        for o in moving:
            o.hide_render = group_ is static
        bpy.ops.object.select_all(action='DESELECT')
        for o in group_:
            o.select_set(True)
        bpy.context.view_layer.objects.active = group_[0]
        bpy.ops.object.bake(type='AO', margin=4, use_clear=clear_image, target='IMAGE_TEXTURES')
    for o in moving + hidden:
        o.hide_render = bool(o.get('hidden'))  # optional parts stay out of the preview renders too
    for o, original in swapped:
        copy = o.data; o.data = original; bpy.data.meshes.remove(copy)
    bpy.data.objects.remove(ground, do_unlink=True)
    for o in hardware:
        o.data.uv_layers.active = o.data.uv_layers[0]
    # JPEG keeps the GLB small; the exporter keeps a JPEG image as JPEG.
    path = OUTPUT/(stem+'-ao.jpg')
    image.file_format = 'JPEG'
    image.save(filepath=str(path), quality=int(os.environ.get('AO_QUALITY', '88')))
    saved = bpy.data.images.load(str(path))
    saved.colorspace_settings.name = 'Non-Color'
    saved.pack()
    for m in materials:
        m.node_tree.nodes['baked ambient occlusion'].image = saved
    bpy.data.images.remove(image)
    return {'image': path.name, 'size_px': size, 'jpeg_bytes': path.stat().st_size, 'samples': samples,
            'distance_m': distance, 'uv_map': AO_UV, 'texcoord': 1, 'ground_plane': True,
            'moving_parts_baked_separately': sorted(o.name for o in moving),
            'decal_area_share_below': decal_share, 'decals_without_occlusion': decals,
            'clear_without_occlusion': clear, 'hidden_while_baking': sorted(o.name for o in hidden),
            'clear_faces_removed_while_baking': sorted(o.name for o, _ in swapped),
            'uv_packing': packing, 'uv_coverage': round(coverage, 3)}


def finish(model):
    from datetime import datetime, timezone
    root = bpy.data.objects.get({'1053':'IBM 1053 console printer','2741':'IBM 2741 desktop APL terminal','5471':'IBM 5471 System 3 console','trs80':'TRS-80 Model I desktop system','pcdual':'IBM PC dual monitor workstation','3279':'IBM 3279 graphics workstation','029':'IBM 029 keypunch','cor24':'COR24 TB development board','macbook':'MacBook Pro M1 Max'}[model])
    for o in PARTS:
        if o.parent is None:o.parent = root
    carrier=bpy.data.objects.get('selectric_carrier')
    if carrier:carrier.parent=root
    bpy.context.view_layer.update()
    logical_count=len([o for o in bpy.context.scene.objects if o.type=='MESH'])
    if os.environ.get('COMPACT_'+model,'1')=='1':
        logical_count=compact_1053(root)
    hardware = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    points = [o.matrix_world @ v.co for o in hardware for v in o.data.vertices]
    bounds = [[min(p[i] for p in points), max(p[i] for p in points)] for i in range(3)]
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    stem = model if model in ('trs80','pcdual','cor24','macbook') else 'ibm'+model
    ambient_occlusion = None
    if model in os.environ.get('BAKE_AO', '1053,2741,5471,trs80,pcdual,3279,029,cor24,macbook').split(','):
        ambient_occlusion = bake_ao(stem, hardware, bounds)
    scene['dimension_status'] = 'Provisional photographic proportions. 2741 OEM desk envelope does not constrain desktop shell.'
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for o in root.children_recursive:o.select_set(True)
    for o in hardware:
        o['semantic_name'] = o.name
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    mechanism_config=None
    if carrier:
        travel_columns=125 if model=='5471' else 130
        mechanism_config={'version':1,'model':model,'nodes':{'carrier':'selectric_carrier','tilt':'selectric_tilt','spin':'selectric_spin'},'pitch_m':.00254,'max_column':travel_columns,'left_x_m':-travel_columns*.00254/2,'rest_x_m':float(carrier.location.x),'max_tilt_deg':20,'coordinate_system':'glTF Y-up; carrier +X, tilt local X, spin local Y','accuracy':'10 CPI travel; illustrative tilt range and timing, not verified Selectric character coding'}
        (OUTPUT/'mechanism.json').write_text(json.dumps(mechanism_config,indent=2)+'\n')
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT/(stem+'.glb')), use_selection=True, export_extras=True)
    import struct
    glb_data=(OUTPUT/(stem+'.glb')).read_bytes()
    gltf=json.loads(glb_data[20:20+struct.unpack_from('<I',glb_data,12)[0]])
    triangle_count=sum(gltf['accessors'][p['indices']]['count']//3 for m in gltf['meshes'] for p in m['primitives'])
    draw_calls=sum(len(m['primitives']) for m in gltf['meshes'])
    bpy.ops.wm.obj_export(filepath=str(OUTPUT/(stem+'.obj')), export_selected_objects=True)
    # Check an independent round-trip scene while preserving the production scene.
    original = scene
    test_scene = bpy.data.scenes.new('GLB round-trip validation')
    bpy.context.window.scene = test_scene
    # The importer reuses a 'glTF Material Output' group by name and expects
    # all of its inputs; ours has only Occlusion, so step it aside meanwhile.
    occlusion_group = bpy.data.node_groups.get('glTF Material Output')
    if occlusion_group:occlusion_group.name = 'glTF Material Output (export)'
    bpy.ops.import_scene.gltf(filepath=str(OUTPUT/(stem+'.glb')))
    imported = [o for o in test_scene.objects if o.type == 'MESH']
    if mechanism_config:assert set(mechanism_config['nodes'].values()) <= {o.name.removesuffix('.001') for o in test_scene.objects}, 'Motion pivots lost on export'
    assert {o.name for o in hardware} == {o.get('semantic_name') for o in imported}, 'GLB semantic identities changed'
    bpy.context.view_layer.update()
    # Import applies glTF's axis conversion back to Blender coordinates.
    ip = [o.matrix_world @ v.co for o in imported for v in o.data.vertices]
    imported_bounds = [[min(p[i] for p in ip), max(p[i] for p in ip)] for i in range(3)]
    assert max(abs(bounds[i][j]-imported_bounds[i][j]) for i in range(3) for j in range(2)) < .002, 'GLB bounds changed'
    bpy.context.window.scene = original
    for o in list(test_scene.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.scenes.remove(test_scene)
    if occlusion_group:
        imported_group = bpy.data.node_groups.get('glTF Material Output')
        if imported_group:bpy.data.node_groups.remove(imported_group)
        occlusion_group.name = 'glTF Material Output'
    scene.render.engine = 'CYCLES'
    scene.view_settings.exposure = -1.2
    scene.cycles.samples = int(os.environ.get('RENDER_SAMPLES', '32'))
    scene.cycles.use_denoising = True
    device = use_device(scene)
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new('neutral studio')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.25,.28,.32,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
    # Stage goes into the native scene only, never into the exported hardware.
    floor = box('render stage', (0,0,-.019), (200,200,.02), mat('stage',(.14,.17,.20),0,.8), 0)
    for name, loc, power, size in [('key',(.4,-.7,1.3),100,1),('fill',(-.8,-.2,.7),70,.8),('rim',(.2,.8,1),130,.7)]:
        data = bpy.data.lights.new(name,'AREA'); data.energy = power; data.shape = 'DISK'; data.size = size
        o = bpy.data.objects.new(name,data); scene.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0,0,.1))-o.location).to_track_quat('-Z','Y').to_euler()
    views = [('overview',(.70,-.9,.68),(0,0,.12),.86),('front',(0,-1,.38),(0,0,.12),.72),('left',(-.75,-.8,.52),(0,0,.12),.82),('right',(.75,-.8,.52),(0,0,.12),.82),('top',(0,-.05,1.2),(0,0,.10),.70),('detail',(.23,-.50,.48),(0,-.07,.14),.48)]
    if model == '2741':
        views[0] = ('overview',(.70,-.9,.74),(0,0,.10),.90)
        scene['dimension_status'] = 'True scale: cover top 190.5 mm above the desk (IBM A27-3002-0 p15: 36.5 in overall on a 29 in desk top); width, depth and vertical proportions from the photo fit (scripts/landmark_fit/2741/fit.py: 0.75 in key pitch, 13 in position scale, known focal length).'
    if model=='trs80':
        scene['dimension_status']='Keyboard 424 x 205 x 85 mm and monitor 400 x 310 x 280 mm constrained by Museums Victoria HT1839; photo-led expansion fascia and upright disk orientation, rear fittings inferred.'
        views=[('overview',(.85,-1.30,.91),(.035,-.015,.205),.92),('front',(.035,-1.4,.68),(.035,-.015,.205),.82),('left',(-.9,-1.2,.8),(.035,-.015,.205),.94),('right',(.9,-1.2,.8),(.035,-.015,.205),.94),('top',(.035,-.015,1.5),(.035,-.015,0),.92),('detail',(.40,-.72,.66),(.05,-.20,.065),.53)]
    if model=='pcdual':
        scene['dimension_status']='5150-style chassis nominal 500 x 410 x 142 mm; monitor and keyboard dimensions inferred from supplied photograph and GLB.'
        views=[('overview',(1.2,-1.8,1.05),(.215,-.04,.22),1.30),('front',(.215,-1.8,.80),(.215,-.04,.22),1.20),('left',(-1.2,-1.7,1.0),(.215,-.04,.22),1.36),('right',(1.5,-1.7,1.0),(.215,-.04,.22),1.36),('top',(.215,-.04,1.8),(.215,-.04,0),1.32),('detail',(.40,-.90,.65),(0,-.29,.06),.66)]
        views += [('perspective',(1.2,-1.8,1.0),(.215,-.04,.22),1.30),('front-perspective',(.215,-1.8,.80),(.215,-.04,.22),1.20)]
    if model in ('3279','029','cor24','macbook'):
        specs={
          '3279':((0,-.02,.27),1.18,(1.0,-1.5,.95),(0,-1.6,.78),1.0),
          '029':((0,0,.65),1.95,(1.8,-2.5,1.95),(0,-2.6,1.6),1.75),
          'cor24':((0,0,.002),.125,(.08,-.10,.14),(0,-.10,.13),.115),
          'macbook':((0,.015,.12),.62,(.45,-.65,.55),(0,-.65,.46),.52)}
        aim,scale,oblique,frontal,frontscale=specs[model]
        views=[('overview',oblique,aim,scale),('front',frontal,aim,frontscale),('left',(-oblique[0],oblique[1],oblique[2]),aim,scale),('right',oblique,aim,scale),('top',(aim[0],aim[1],max(.4,scale*2)),aim,scale),('detail',(oblique[0]*.65,oblique[1]*.65,oblique[2]*.8),aim,scale*.67),('perspective',oblique,aim,scale),('front-perspective',frontal,aim,frontscale)]
        scene['dimension_status']='Photo-led provisional scale and hidden details; dimensions require measured hardware or drawings.'
    if model=='trs80':views += [('perspective',(.85,-1.30,.80),(.035,-.015,.190),.92),('front-perspective',(.035,-1.30,.55),(.035,-.015,.190),.82)]
    if model=='cor24':
        for light in [o for o in scene.objects if o.type=='LIGHT']:
            light.location *= .16;light.data.energy *= .0256;light.data.size *= .16
    for name, loc, aim, scale in views:
        data = bpy.data.cameras.new(name); data.type = 'ORTHO'; data.ortho_scale = scale
        if name in ('perspective','front-perspective'):data.type='PERSP';data.lens=(50 if model in ('pcdual','3279','029','macbook') else 55 if model=='cor24' else 58 if name=='perspective' else 60);data.sensor_width=36
        cam = bpy.data.objects.new('camera '+name,data); scene.collection.objects.link(cam); cam.location = loc
        cam.rotation_euler = (Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.camera = cam
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = str(OUTPUT/(name+'.png'))
        bpy.ops.render.render(write_still=True)
    scene.camera = bpy.data.objects['camera overview']
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/(stem+'.blend')))
    report = {'model':model,'generated_utc':datetime.now(timezone.utc).isoformat(),'blender':bpy.app.version_string,'device':device,'mesh_count':len(hardware),'logical_component_count':logical_count,'triangle_count':triangle_count,'draw_calls':draw_calls,'glb_bytes':len(glb_data),'bounds_m':bounds,'dimensions_m':[b-a for a,b in bounds],'glb_round_trip':'mesh names and bounds passed','dimension_status':scene['dimension_status'],'objects':sorted(o.name for o in hardware),'remaining_mismatches':['Absolute shell dimensions inferred','Small legends and rear fittings provisional','2741 desk configuration not modeled; photographed desktop unit targeted']}
    if model=='trs80':
        report['dimension_status']=scene['dimension_status'];report['remaining_mismatches']=['Expansion-interface front height matched to supplied photo; museum lists a different overall height','Disk enclosure inferred from photo and museum unit rotated upright','Rear monitor controls and cable routes inferred','CRT coating and fine wear remain approximate'];report['reference']='https://vintagecomputer.com/tandy-trs-80-model-i.html'
    if model=='pcdual':
        report['dimension_status']=scene['dimension_status'];report['reference']='references/ibmpc-dual-photo.jpg';report['remaining_mismatches']=['Monitor rear geometry and complete second monitor inferred beyond photo crop','Exact Model F key outlines and spacing provisional','CRT artwork redrawn rather than captured from hardware','Chassis variant and absolute screen dimensions provisional']
    if model in ('3279','029','cor24','macbook'):
        report['dimension_status']=scene['dimension_status'];report['remaining_mismatches']=['Scale and hidden geometry inferred from references','Exact labels and layouts provisional','Materials and small fittings need measured reference']
    if ambient_occlusion:
        report['ambient_occlusion'] = ambient_occlusion
        without = set(ambient_occlusion['decals_without_occlusion']) | set(ambient_occlusion['clear_without_occlusion'])
        assert all(('occlusionTexture' in m) == (m['name'] not in without) for m in gltf['materials']), 'Occlusion must be on every material except small printed overlays and clear parts'
    (OUTPUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('CONSOLE_BUILD_COMPLETE',model)
