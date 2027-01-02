"""Clean procedural IBM 5100 Model C exterior study; meters, Z-up, front -Y.

Photo-led proportions, not a measured replica. Trellis is comparison-only.
No mesh, material, texture, or geometry is extracted from the Trellis asset.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--device',choices=['CPU','OPTIX'],default='CPU')
p.add_argument('--samples',type=int,default=40)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
parts=[]
# Photo-estimated front rake. Positive Y is back into the case.
FRONT_ASSEMBLY_SETBACK=.020
# Step 035 (console-3D spot feedback): the photos put the front panel 35 mm further
# forward and the keyboard deck correspondingly shallower than the overhead-photo
# homography gave (its rows were 25 mm apart against a 20 mm column pitch). The
# cover lip, openings and front assembly move forward; the case keeps 609.6 mm.
FRONT_SHIFT=-.035
COVER_FRONT=-.123+FRONT_SHIFT
KEYBOARD_PLANE_LIFT=.005
FRONT_RAKE_DEG=8.0
FRONT_SLOPE=math.tan(math.radians(FRONT_RAKE_DEG))
def front_y(y,z):return y+FRONT_SLOPE*(z-.079)
front_shear=Matrix(((1,0,0,0),(0,1,FRONT_SLOPE,-FRONT_SLOPE*.079),(0,0,1,0),(0,0,0,1)))


def mat(name,rgb,rough=.4,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
 s=m.node_tree.nodes['Principled BSDF'];s.inputs['Base Color'].default_value=(*rgb,1);s.inputs['Roughness'].default_value=rough;s.inputs['Metallic'].default_value=metal
 return m
palette=json.loads((ROOT/'models/presentation-palette.json').read_text())
shell=mat('warm gray outer cover',palette['cover_linear'],.38)
keyboard=mat('light warm gray keyboard surround',palette['keyboard_surround_linear'],.38)
fascia=mat('yellow sand tan front fascia',palette['front_panel_linear'],.43)
cartridge_reel=mat('cartridge ivory reels',(.48,.465,.395),.38)
cartridge_white=mat('cartridge white reels and rollers',(.80,.80,.76),.35)
base=mat('lower case seam',(.22,.225,.205),.55)
white=mat('white sculpted keycaps',(.92,.92,.88),.32)
gray_key=mat('charcoal gray function keycaps',(.075,.085,.09),.35)
black=mat('charcoal recesses',(.018,.022,.021),.48)
rubber=mat('rubber feet',(.015,.016,.015),.8)
# Stable name: viewers find this material to swap in a live screen texture.
SCREEN_MATERIAL='5100 display screen'
glass=mat(SCREEN_MATERIAL,(.055,.060,.057),.24)
glass.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.18
glass.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value=.18
chrome=mat('satin metal',(.46,.49,.48),.25,.8)
red=mat('red power rocker',(.52,.018,.009),.3)
slotmat=mat('tape drive interior',(.008,.010,.009),.65)

def register(o,name,m):
 o.name=name;o.data.materials.append(m);parts.append(o);return o

def bevel(o,r=.002,n=3):
 if r:
  # Smooth bevels with flat faces from weighted normals; flat shading split
  # every face corner on export and made the GLB about four times larger.
  o.data.shade_smooth()
  bm=bmesh.new();bm.from_mesh(o.data)
  for e in bm.edges:
   if e.is_manifold and e.calc_face_angle(0)>math.radians(60):e.smooth=False
  bm.to_mesh(o.data);bm.free()
  mod=o.modifiers.new('manufactured edge radii','BEVEL');mod.width=r;mod.segments=n
  mod=o.modifiers.new('weighted surface normals','WEIGHTED_NORMAL');mod.keep_sharp=True;mod.weight=40
 return o

def box(name,loc,size,m,r=.001):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return bevel(register(o,name,m),r)

def mesh(name,verts,faces,m,r=0,n=3):
 data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update();o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o)
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
 return bevel(register(o,name,m),r,n)

def profile(name,x0,x1,yz,m,r):
 n=len(yz);verts=[(x,y,z) for x in (x0,x1) for y,z in yz]
 return mesh(name,verts,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m,r)

def cut(o,loc,size,rotation=(0,0,0),raked=False,top_corner_r=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);c=bpy.context.object;c.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 c.rotation_euler=rotation
 if top_corner_r:
  # Round the opening's two upper corners as seen from the front (the cutter's
  # upper edges that run front to back, along Y).
  bm=bmesh.new();bm.from_mesh(c.data)
  edges=[e for e in bm.edges if all(v.co.z>0 for v in e.verts) and abs(e.verts[0].co.x-e.verts[1].co.x)<1e-9]
  bmesh.ops.bevel(bm,geom=edges,offset=top_corner_r,offset_type='OFFSET',segments=8,profile=.5,affect='EDGES',clamp_overlap=False)
  bm.to_mesh(c.data);bm.free()
 if raked:
  bpy.context.view_layer.update()
  transform=c.matrix_world.inverted()@front_shear@c.matrix_world
  for vertex in c.data.vertices:vertex.co=transform@vertex.co
 bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('machined opening','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=c
 # Boolean must precede the edge treatment.
 bpy.ops.object.modifier_move_up(modifier=mod.name)
 if o.modifiers.find(mod.name)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
 bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(c,do_unlink=True)

def cylinder(name,loc,radius,depth,m,axis='Y'):
 rot=(math.pi/2,0,0) if axis=='Y' else (0,math.pi/2,0) if axis=='X' else (0,0,0)
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=radius,depth=depth,location=loc,rotation=rot)
 o=register(bpy.context.object,name,m)
 for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
 return bevel(o,.00045,2)

def printmat(name,file,transparent=False):
 m=mat(name,(1,1,1),.5)
 nodes=m.node_tree.nodes;tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(ROOT/'textures'/file));tex.image.pack()
 s=nodes['Principled BSDF'];m.node_tree.links.new(tex.outputs['Color'],s.inputs['Base Color'])
 if transparent:
  m.node_tree.links.new(tex.outputs['Alpha'],s.inputs['Alpha']);m.surface_render_method='DITHERED'
 return m

def decal(name,points,m,uv=None):
 # Plain surface mesh; supplied corner order controls texture orientation.
 o=mesh(name,points,[tuple(range(len(points)))],m)
 o.data.uv_layers.new(name='print UV')
 uv=uv or [(0,0),(1,0),(1,1),(0,1)]
 for loop in o.data.loops:o.data.uv_layers.active.data[loop.index].uv=uv[loop.vertex_index]
 return o

def panel_print(name,x,y,z,w,h,m):
 return decal(name,[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],m)

# Keyboard deck slope: 0.19 (10.8 deg) before step 035; the mfk-bern photo's row
# foreshortening against its column pitch fits about 6 deg.
DECK_SLOPE=.105
def case_deck_z(y):return .047+(y+.292)*DECK_SLOPE # the keyboard deck, at the case
# One continuous clean enclosure; screen and tape recesses are real openings.
# Spot note 20261222-194453 (norsk-teknisk; Museum Enter and mfk-bern photos agree):
# the top cover slopes down toward the rear (203 mm is the front height), and its
# front edge is a square hood lip over the recessed panels (was a 16 x 13 mm
# chamfer that made the top slope into the front), with the side panels' front
# edges running straight down from it.
TOP_SLOPE=.06 # 3.4 deg; 26 mm lower at the rear
TOP_FRONT_Y=front_y(COVER_FRONT,.200)
def top_z(y):return .200-TOP_SLOPE*max(0,y-TOP_FRONT_Y)
CASE_PROFILE=[(-.305,.012),(.305,.012),(.305,top_z(.291)-.016),(.291,top_z(.291)),(TOP_FRONT_Y,.200),(COVER_FRONT,case_deck_z(COVER_FRONT)),(-.292,.047),(-.305,.040)]
case=profile('continuous molded IBM 5100 enclosure',-.2215,.2215,CASE_PROFILE,shell,0)
# Spot note 20261228-142840 (norsk-teknisk): "the casing should be more curvy".
# The old uniform 8 mm bevel ran after the openings were cut, and its overlap
# clamp (global in Blender) shrank every case edge to about 0.3 mm: a sharp box.
# Now the outer shell is rounded first, edge by edge, then the openings are cut.
# Radii from the Museum Enter photo (private, references/private/5100/enter-front.jpg;
# 0.26 mm/px at the front face, from the 445 mm width in the maintenance manual):
# - top/side and rear edges: the side vents bend over the edge through about
#   36-40 px, 10 mm (the vents below follow the same radius);
# - front edges of the side cheeks (side to front face): a lit 6 mm band;
# - hood lip top edge: 4 mm, so the 5 mm square lip of step 042 keeps a face;
# - keyboard deck, nose and base front edges to the sides: 4 mm; nose edges 3 mm.
CASE_EDGE_R=.010
# Weight per profile segment i (profile point i to i+1), for the side edges it makes:
# bottom, rear face, rear chamfer, top, hood front face, deck, nose, base front.
CASE_SIDE_WEIGHTS=[0,1,1,1,.6,.4,.4,.4]
# Weight per profile point, for the edge running across the width there.
CASE_CROSS_WEIGHTS=[0,0,.6,.6,.4,0,.3,.3]
def round_case(o):
 n=len(CASE_PROFILE);weight={}
 for i,w in enumerate(CASE_SIDE_WEIGHTS):
  for base in (0,n):weight[frozenset((base+i,base+(i+1)%n))]=w
 for i,w in enumerate(CASE_CROSS_WEIGHTS):weight[frozenset((i,i+n))]=w
 attr=o.data.attributes.get('bevel_weight_edge') or o.data.attributes.new('bevel_weight_edge','FLOAT','EDGE')
 for e in o.data.edges:attr.data[e.index].value=weight.get(frozenset(e.vertices),0)
 bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('molded case radii','BEVEL');mod.limit_method='WEIGHT';mod.width=CASE_EDGE_R;mod.segments=8;mod.use_clamp_overlap=False
 bpy.ops.object.modifier_apply(modifier=mod.name)
 o.data.shade_smooth()
 bm=bmesh.new();bm.from_mesh(o.data)
 for e in bm.edges:
  if e.is_manifold and e.calc_face_angle(0)>math.radians(60):e.smooth=False
 bm.to_mesh(o.data);bm.free()
 mod=o.modifiers.new('weighted surface normals','WEIGHTED_NORMAL');mod.keep_sharp=True;mod.weight=40
round_case(case)
cut(case,(-.1395,-.120+FRONT_SHIFT,.142),(.125,.045,.096),raked=True)
# Tape slot runs 101.5 mm deep (was 45 mm) so the cartridge can sit in the bay
# (spot note 20261222-113830). One cut: a separate deeper cut after the common
# pocket left an exact-boolean bridge triangle across the front opening.
cut(case,(.1165,-.09175+FRONT_SHIFT,.120),(.174,.1015,.054),raked=True)
# Common pocket leaves the top lip and side cheeks overhanging the complete fascia.
cut(case,(0,-.115+FRONT_SHIFT,.139),(.416,.080,.112),raked=True,top_corner_r=.006) # upper corners r 6 mm (Enter photo: the lip band turns down into the cheeks on a 6 mm inner radius); 5 mm hood lip; a 10 mm lip hid the upper panel legends in mfk-bern
box('lower case joint',(0,0,.014),(.439,.604,.010),base,.003)
box('lower front trim',(0,-.304,.022),(.435,.004,.018),shell,.002)
for x in (-.177,.177):
 for y in (-.246,.245):cylinder('rubber support foot',(x,y,.007),.013,.014,rubber,'Z')

# Complete front assembly is set behind the overhanging cover.
# CRT glass retains its additional 10.5–15 mm recess behind the bezel.
front_parts_start=len(parts)
# Spot note 20261222-194453: the CRT sits in a slanted, cover-coloured funnel bezel
# (widest on the left, as in mfk-bern), not a flat tan frame with a square hole.
bezel_outer=[(-.2065,.090),(-.0725,.090),(-.0725,.194),(-.2065,.194)]
bezel_inner=[(-.1875,.100),(-.0775,.100),(-.0775,.182),(-.1875,.182)]
frame=mesh('slanted CRT bezel',[(x,-.123,z) for x,z in bezel_outer]+[(x,-.1075,z) for x,z in bezel_inner],[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],shell)
box('CRT recessed black well',(-.1345,-.102,.142),(.117,.008,.094),black,.003)
verts=[];faces=[];nx=40;nz=32
for row in range(nz+1):
 z=-.040+.080*row/nz
 corner=max(0,abs(z)-.030)
 limit=.044+math.sqrt(max(0,.010**2-corner**2))
 for col in range(nx+1):
  x=-limit+2*limit*col/nx
  bulge=.0045*max(0,1-(x/.054)**2)*max(0,1-(z/.040)**2)
  verts.append((-.1325+x,-.108-bulge,.141+z))
for row in range(nz):
 for col in range(nx):
  i=row*(nx+1)+col;faces.append((i,i+1,i+nx+2,i+nx+1))
crt=mesh('smooth convex dark gray CRT',verts,faces,glass)
for f in crt.data.polygons:f.use_smooth=True
# Screen UVs span the visible glass: u left to right, v bottom to top as seen from the front.
screen_uv=crt.data.uv_layers.new(name='UVMap')
for loop in crt.data.loops:
 i=loop.vertex_index;screen_uv.data[loop.index].uv=((i%(nx+1))/nx,(i//(nx+1))/nz)

# Model C: central controls and four upper switches, per IBM pages 2-9/2-39.
operator_panel=box('central operator control panel',(-.020,-.125,.144),(.096,.011,.101),fascia,.002)
panel_print('operator panel printing',-.020,-.1311,.144,.092,.097,printmat('operator legends','5100-control-print.png',True))
box('upper tape control panel',(.1165,-.125,.171),(.174,.011,.045),fascia,.002)
panel_print('upper switch legends',.1165,-.1311,.171,.170,.042,printmat('upper control legends','5100-switch-print.png'))
cylinder('brightness dial',(-.053,-.135,.167),.0065,.007,white)
knob=box('brightness pointer',(-.053,-.140,.164),(.0028,.005,.008),white,.0006);knob.rotation_euler.y=-.4
box('display width switch mount',(-.026,-.133,.167),(.018,.004,.011),black,.001)
box('display width switch',(-.026,-.137,.167),(.014,.005,.008),white,.001)
for z in (.174,.162):
 cylinder('status lamp rim',(.008,-.133,z),.0026,.002,chrome)
 cylinder('inactive status lamp',(.008,-.1345,z),.0019,.0015,black)
# Photo: a thin red horizontal lever in the upper half of a tall recessed slot.
# Cut the fascia rather than placing a red pushbutton on its face.
cut(operator_panel,(-.026,-.125,.1295),(.0195,.035,.039))
box('power switch sand well back',(-.026,-.112,.1295),(.019,.002,.039),fascia,.0003)
for x0,x1 in [(-.03575,-.03515),(-.01685,-.01625)]:
 profile('power switch inset side wall',x0,x1,[(-.1311,.110),(-.113,.113),(-.113,.149),(-.1311,.149)],fascia,.0002)
profile('power switch lower ramp',-.0355,-.0165,[(-.1311,.110),(-.113,.113),(-.113,.116),(-.1311,.112)],fascia,.0002)
box('power switch upper cavity',(-.026,-.1155,.137),(.019,.001,.024),black,.0003)
box('black power switch paddle',(-.026,-.1215,.137),(.017,.004,.020),black,.0005)
box('horizontal red power switch lever',(-.026,-.126,.137),(.0165,.004,.0028),red,.0005)
power_switch_spec={'opening_width_mm':19.5,'opening_height_mm':39,'red_lever_width_mm':16.5,'red_lever_height_mm':2.8,'red_lever_recess_mm':3.1,'evidence':'User photo close-up, /disk1/Screenshot 2026-11-12 at 4.22.34 PM.png; estimated relative proportions'}

# Spot note 20261222-113010 (mfk-bern photo): the second section is a blank
# panel that separates the first switch from the other two; no BASIC/APL switch.
for x in (.0817,.1513,.1861):
 box('upper toggle recess',(x,-.133,.169),(.014,.004,.021),black,.001)
 box('ivory upper toggle',(x,-.137,.170),(.010,.007,.016),white,.001)
# Panel division lines are visible in the service drawing and museum photos.
for x in (.0643,.0991,.1339,.1687):box('control panel division',(x,-.1313,.171),(.00035,.00035,.042),base,0)

# Horizontal inserted cartridge, rather than a fictional front-facing cassette.
box('tape bay rear shadow',(.1165,-.063,.120),(.170,.004,.050),slotmat,.002) # at the back of the deepened bay
box('tape slot upper rail',(.1165,-.124,.147),(.172,.009,.003),chrome,.0005)
box('tape slot lower ledge',(.1165,-.130,.093),(.175,.017,.004),fascia,.001)
clear=mat('clear cartridge cover',(.70,.74,.70),.18)
clear.diffuse_color=(.70,.74,.70,.22)
shader=clear.node_tree.nodes['Principled BSDF'];shader.inputs['Alpha'].default_value=.22
shader.inputs['Transmission Weight'].default_value=.35;clear.surface_render_method='DITHERED'
# Clearer and glossier so the reels, rollers and label read through it (spot note 20261222-114021).
clear.diffuse_color=(.70,.74,.70,.12);shader.inputs['Alpha'].default_value=.12;shader.inputs['Roughness'].default_value=.06
# Spot notes 20261222-113830/114021 (mfk-bern photo): the cartridge sits in the
# slot with only its clear front lip proud of the panel, and shows its parts:
# a metal base plate, two white reels with dark tape packs at the back, white
# guide rollers at the front corners, a dark "IBM Data Cartridge" label band
# under the clear top, and clear walls with visible edges. The slot is deepened
# so the bay behind it stays dark (see the tape slot cut above).
CARTRIDGE_FRONT_Y=-.1395 # 8.4 mm proud of the panel face (-.1311), was 46 mm
CARTRIDGE_DEPTH=.067
CARTRIDGE_Z=(.095,.1352) # seated on the lower ledge; 40.25 mm tall as before
CARTRIDGE_X=(.0395,.1935)
cf,cb=CARTRIDGE_FRONT_Y,CARTRIDGE_FRONT_Y+CARTRIDGE_DEPTH;cy=(cf+cb)/2;z0,z1=CARTRIDGE_Z;cz=(z0+z1)/2
cx0,cx1=CARTRIDGE_X;ccx=(cx0+cx1)/2;cw=cx1-cx0
cartridge_parts_start=len(parts)
box('cartridge metal base plate',(ccx,cy,z0+.0015),(cw-.002,CARTRIDGE_DEPTH-.004,.003),chrome,.0005)
box('cartridge transparent top',(ccx,cy,z1-.001),(cw,CARTRIDGE_DEPTH,.002),clear,.0008)
for x in (cx0+.0012,cx1-.0012):box('cartridge side wall',(x,cy,cz+.0015),(.0024,CARTRIDGE_DEPTH,z1-z0-.003),clear,.0006)
box('cartridge front wall',(ccx,cf+.0012,cz+.0015),(cw,.0024,z1-z0-.003),clear,.0006)
box('cartridge front lip',(ccx,cf+.0005,z0+.0045),(cw+.002,.004,.006),clear,.0008)
box('cartridge rear wall',(ccx,cb-.0012,cz+.0015),(cw,.0024,z1-z0-.003),clear,.0006)
# Clear corner posts make the box edges read through the transparent shell.
for x in (cx0+.0015,cx1-.0015):box('cartridge clear corner post',(x,cf+.0015,cz+.0015),(.003,.003,z1-z0-.003),clear,.0008)
reel_y=cb-.027
for x in (.083,.150):
 cylinder('cartridge tape pack',(x,reel_y,z0+.017),.0175,.026,slotmat,'Z')
 cylinder('cartridge white reel flange',(x,reel_y,z1-.0045),.0215,.0018,cartridge_white,'Z')
 cylinder('cartridge white reel flange',(x,reel_y,z0+.0045),.0215,.0018,cartridge_white,'Z')
 cylinder('cartridge reel hub',(x,reel_y,z1-.0032),.006,.0012,chrome,'Z')
for x in (cx0+.009,cx1-.009):
 cylinder('cartridge white guide roller',(x,cf+.010,z0+.012),.0055,.016,cartridge_white,'Z')
 cylinder('cartridge guide roller pin',(x,cf+.010,z0+.0205),.0018,.0012,chrome,'Z')
cartridge_label=printmat('cartridge label print','5100-cartridge-label.png')
box('cartridge dark label band',(ccx,cf+.009,z1-.0028),(cw-.010,.010,.0012),black,.0003)
decal('cartridge label print',[(cx0+.006,cf+.004,z1+.0002),(cx1-.006,cf+.004,z1+.0002),(cx1-.006,cf+.014,z1+.0002),(cx0+.006,cf+.014,z1+.0002)],cartridge_label) # printed on the clear top
CARTRIDGE_THICKNESS_SCALE=1.0 # the cartridge is now built at its full height
cartridge_parts=set(parts[cartridge_parts_start:])

# Transform the complete front assembly in its construction frame once.
# This keeps bezel, glass, control panels and openings aligned under rotation.
for obj in parts[front_parts_start:]:
 bpy.context.view_layer.update()
 transform=obj.matrix_world.inverted()@front_shear@obj.matrix_world
 for vertex in obj.data.vertices:
  world=obj.matrix_world@vertex.co
  world.y+=FRONT_ASSEMBLY_SETBACK+FRONT_SHIFT
  vertex.co=obj.matrix_world.inverted()@front_shear@world
 obj.data.update()
# Acceptance uses rake-relative depth, not world Y alone.
assert -.1311+FRONT_ASSEMBLY_SETBACK+FRONT_SHIFT>COVER_FRONT, 'Control faces must be behind cover'
assert -.123+FRONT_ASSEMBLY_SETBACK+FRONT_SHIFT>COVER_FRONT, 'Bezel must be behind cover'
assert -.108-.0045>- .123, 'Glass must remain behind bezel'

# Sloping keyboard tray, separated caps, and original printed legends.
slope=DECK_SLOPE;angle=math.atan(slope)
def case_deck(y):return .047+(y+.292)*slope
def deck(y):return case_deck(y)+KEYBOARD_PLANE_LIFT
# Separate raised mounting panel follows the keyboard slope and has a visible rim.
yf,yr=-.299,COVER_FRONT-.001
# Rows and well outlines were traced 25 mm apart (overhead-photo homography);
# fitted to the mfk-bern photo they are 18 mm apart against a 20 mm column pitch.
# The top row's back edge (traced -.156) sits 25.6 mm in front of the panel,
# as in the photo; the block compresses toward it, leaving more palm rest.
KB_SCALE=.72
KB_TOP=yr-.0256
def kb(y):return KB_TOP+(y+.156)*KB_SCALE
keyboard_mount=profile('raised keyboard mounting plane',-.211,.211,[(yf,case_deck(yf)+.0005),(yr,case_deck(yr)+.0005),(yr,deck(yr)),(yf,deck(yf))],keyboard,.0015)
# Photo-traced well boundaries preserve group gutters and the spacebar notch.
# Their floors sit above the lower case, so only the raised mounting panel is cut.
# Cutting the nearly coplanar case deck creates invalid bridge faces at the fascia.
keyboard_layout=json.loads((ROOT/'models/keyboard-layout.json').read_text())
for well in keyboard_layout['wells']:well['outline']=[[x,kb(y)] for x,y in well['outline']]
for k in keyboard_layout['keys']:
 k['y']=kb(k['y']);k['depth']*=KB_SCALE;k['outline']=[[x,kb(y)] for x,y in k['outline']];k['legend_center']=[k['legend_center'][0],kb(k['legend_center'][1])]
def traced_well(name,outline):
 n=len(outline)
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 verts=[(x,y,deck(y)+height) for height in (-.005,.011) for x,y in outline]
 cutter=mesh(name+' cutter',verts,faces,black);parts.remove(cutter)
 for target in (keyboard_mount,):
  bpy.context.view_layer.objects.active=target
  modifier=target.modifiers.new('photo traced key aperture','BOOLEAN');modifier.operation='DIFFERENCE';modifier.solver='EXACT';modifier.object=cutter
  while target.modifiers.find(modifier.name)>0:bpy.ops.object.modifier_move_up(modifier=modifier.name)
  bpy.ops.object.modifier_apply(modifier=modifier.name)
 bpy.data.objects.remove(cutter,do_unlink=True)
 mesh(name+' floor',[(x,y,deck(y)+height) for height in (-.005,-.001) for x,y in outline],faces,black,.0006)
for well in keyboard_layout['wells']:traced_well(well['name'],well['outline'])
strip=box('keyboard instruction strip',(0,kb(-.1385),deck(kb(-.1385))+.004),(.389,.030*KB_SCALE,.004),keyboard,.001);strip.rotation_euler.x=angle
stripmat=printmat('keyboard instruction print','5100-deck-strip.png',True)
decal('keyboard instruction legends',[(-.188,kb(-.153),deck(kb(-.153))+.0062),(.188,kb(-.153),deck(kb(-.153))+.0062),(.188,kb(-.124),deck(kb(-.124))+.0062),(-.188,kb(-.124),deck(kb(-.124))+.0062)],stripmat)
labels=json.loads((ROOT/'textures/5100-key-legends.json').read_text())
atlas=printmat('keycap printed legend atlas','5100-key-legends.png',True)
gray_atlas=printmat('light legends on gray keycaps','5100-gray-key-legends.png',True)
keycount=0

shift_pad=mat('medium gray shift key pad',(.17,.18,.185),.35)
# The CMD key is near black in the mfk-bern photo, darker than the other gray keys.
cmd_key=mat('near black CMD keycap',(.018,.019,.020),.35)
def key_solid(name,outline,cx,cy,w,d,h,m,drop=0):
 """One sculpted cap of height h on the sloped deck; drop lowers it (a pressed key)."""
 n=len(outline);verts=[]
 for inset,height in [(0,0),(.0008,h*.86),(.0015,h),(.0025,h-.0008)]:
  sx=max(.5,1-2*inset/w);sy=max(.5,1-2*inset/d)
  for x,y in outline:
   dx=(x-cx)*sx;dy=(y-cy)*sy/math.cos(angle)
   verts.append((cx+dx,cy+dy*math.cos(angle)-height*math.sin(angle),deck(cy)-.001-drop+dy*math.sin(angle)+height*math.cos(angle)))
 faces=[tuple(reversed(range(n)))]
 for ring in range(3):
  for i in range(n):j=(i+1)%n;faces.append((ring*n+i,ring*n+j,(ring+1)*n+j,(ring+1)*n+i))
 faces.append(tuple(range(3*n,4*n)))
 return mesh(name,verts,faces,m,.0007,2) # two segments suffice for a 0.7 mm radius
def rect(x0,x1,y0,y1):return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]

def traced_key(record):
 global keycount
 label=record['label'];cx,cy=record['x'],record['y'];w,d=record['width'],record['depth']
 m=gray_key if record['gray'] else white
 if label=='CMD':m=cmd_key
 outline=record['outline'];h=.015
 name=('gray' if record['gray'] else 'white')+' key '+label+' '+str(keycount)
 drop=record.get('pressed',0);legend_w=w
 xs=[x for x,y in outline];ys=[y for x,y in outline];x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
 if 'left_step' in record:
  # Vertical L: a low flat step on the left, the full dished cap on the right.
  step=record['left_step'];xm=x0+step['width'];legend_w=x1-xm
  key_solid(name+' left step',rect(x0,xm+.0015,y0,y1),(x0+xm+.0015)/2,cy,xm+.0015-x0,d,step['height'],m)
  key_solid(name,rect(xm,x1,y0,y1),(xm+x1)/2,cy,x1-xm,d,h,m,drop)
 elif 'shift_pad' in record:
  # Dark base cap with a raised, lighter gray pad that carries the outline arrow.
  pad=record['shift_pad'];pw2=w*pad['width_fraction']/2;pd2=d*pad['depth_fraction']/2
  key_solid(name+' base',outline,cx,cy,w,d,pad['base_height'],m,drop)
  key_solid(name+' pad',rect(cx-pw2,cx+pw2,cy-pd2,cy+pd2),cx,cy,2*pw2,2*pd2,h,shift_pad,drop)
  legend_w=2*pw2
 else:
  key_solid(name,outline,cx,cy,w,d,h,m,drop)
 if label!='SPACE':
  idx=labels.index(label);col,row=idx%8,idx//8
  uv=[(col/8,1-(row+1)/10),((col+1)/8,1-(row+1)/10),((col+1)/8,1-row/10),(col/8,1-row/10)]
  lx,ly=record['legend_center'];pw=min(legend_w,.024)*.80;pd=min(d,.023)*.78 # larger legends, as in the photo (were .65/.60)
  points=[]
  for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]:
   y=ly+dy*pd/2;z=deck(y)-.001-drop+h-.00025
   points.append((lx+dx*pw/2,y-h*math.sin(angle),z))
  decal('key legend '+str(keycount),points,gray_atlas if record['gray'] else atlas,uv)
 keycount+=1
for record in keyboard_layout['keys']:traced_key(record)
assert keycount==73 and sum(k['gray'] for k in keyboard_layout['keys'])==10
keypad_layout={'source':'models/keyboard-layout.json','numeric_white_keys':11,'gray_top_row':3,'gray_operator_top':1,'white_operator_column':4,'gray_main_keys':6,'total_gray_keys':10,'method':'Photo-plane trace of all key centers, widths, depths, L-shaped modifiers and well gutters'}

# Photo-constrained vents wrap over the rounded top/side corner.
box('rear shell seam',(0,.301,.055),(.422,.002,.0018),base,.0003)
for side in (-1,1):
 box('side case joint',(side*.2216,.025,.055),(.0006,.55,.001),base,0)
 for i in range(29):
  y=.025+i*.008
  # Over the 10 mm top/side radius (CASE_EDGE_R), 0.1 mm proud (was an 8.1 mm arc over a sharp edge).
  path=[(side*.2216,.103),(side*.2216,.190)]
  for j in range(1,9):
   t=j*math.pi/16;path.append((side*(.2115+.0101*math.cos(t)),.190+.0101*math.sin(t)))
  path.append((side*.2075,.2001))
  verts=[(x,y+dy,z+top_z(y)-.200) for dy in (-.0009,.0009) for x,z in path];n=len(path) # follows the sloped top
  mesh('wrapped ventilation slot '+str(side)+' '+str(i),verts,[(j,j+1,n+j+1,n+j) for j in range(n-1)],slotmat)
badge=box('top IBM badge',(.165,-.066,top_z(-.066)+.0005),(.024,.018,.0008),chrome,.0005);badge.rotation_euler.x=-math.atan(TOP_SLOPE)
decal('top IBM badge print',[(.153,-.075,top_z(-.075)+.0011),(.177,-.075,top_z(-.075)+.0011),(.177,-.057,top_z(-.057)+.0011),(.153,-.057,top_z(-.057)+.0011)],printmat('top badge print','5100-top-badge.png'))

# Bake deliberate bevels/normals, then batch by material for a compact browser asset.
bpy.ops.object.select_all(action='DESELECT')
for o in parts:
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 for mod in list(o.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
 o.select_set(False)
logical=len(parts)
groups={}
# The cartridge keeps its own assemblies under one node, so a viewer can hide it
# (an empty tape bay, as in the norsk-teknisk photo).
CARTRIDGE_NODE='5100 tape cartridge'
for o in parts:groups.setdefault((CARTRIDGE_NODE+': ' if o in cartridge_parts else '')+o.data.materials[0].name,[]).append(o)
for name,members in sorted(groups.items()):
 bpy.ops.object.select_all(action='DESELECT')
 for o in members:o.select_set(True)
 bpy.context.view_layer.objects.active=members[0];bpy.ops.object.join();members[0].name=name+' assembly'
hardware=[o for o in bpy.context.scene.objects if o.type=='MESH']
cartridge_node=bpy.data.objects.new(CARTRIDGE_NODE,None);bpy.context.collection.objects.link(cartridge_node)
for o in hardware:
 if o.name.startswith(CARTRIDGE_NODE+': '):o.parent=cartridge_node
for o in hardware:o['semantic_name']=o.name
bpy.context.view_layer.update()
def bounds(objects):
 points=[o.matrix_world@v.co for o in objects for v in o.data.vertices]
 return [[min(p[i] for p in points),max(p[i] for p in points)] for i in range(3)]
original_bounds=bounds(hardware)
# Baked ambient occlusion for glTF viewers (ported from console-3D bake_ao).
# The atlas only feeds glTF's occlusionTexture; Cycles renders ignore it.
AO_UV='ambient occlusion'
def is_clear(m):
 s=m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
 return bool(s) and (s.inputs['Alpha'].default_value<1 or s.inputs['Transmission Weight'].default_value>=.5)
def material_areas(objects):
 areas={}
 for o in objects:
  for f in o.data.polygons:
   m=o.material_slots[f.material_index].material if f.material_index<len(o.material_slots) else None
   if m:areas[m.name]=areas.get(m.name,0)+f.area
 return areas
def ao_uv_layout(objects):
 low,high,area=1,0,0
 for o in objects:
  d=o.data.uv_layers[AO_UV].data
  for f in o.data.polygons:
   pts=[d[i].uv for i in f.loop_indices]
   area+=abs(sum(pts[i].x*pts[i-1].y-pts[i-1].x*pts[i].y for i in range(len(pts))))/2
   for q in pts:low,high=min(low,q.x,q.y),max(high,q.x,q.y)
 return low,high,area
def gltf_output_group():
 g=bpy.data.node_groups.get('glTF Material Output')
 if g is None:
  g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
 return g
def bake_ao(objects,box_bounds):
 """One shared atlas. Clear parts are hidden and get none; small printed
 overlays (legends, badge) get none, so the surface beneath carries it."""
 extent=max(b-a for a,b in box_bounds)
 size=int(os.environ.get('AO_SIZE','1024'));samples=int(os.environ.get('AO_SAMPLES','512'))
 distance=float(os.environ.get('AO_DISTANCE',str(round(.105*extent,4))));decal_share=float(os.environ.get('AO_DECAL_SHARE','.02'))
 scene=bpy.context.scene
 materials={s.material for o in objects for s in o.material_slots if s.material}
 areas=material_areas(objects);total=sum(areas.values()) or 1
 clear=sorted(m.name for m in materials if is_clear(m))
 decals=sorted(m.name for m in materials if m.name not in clear and any(n.type=='TEX_IMAGE' for n in m.node_tree.nodes) and areas.get(m.name,0)<decal_share*total)
 # Clear parts and print overlays sit a fraction of a millimetre above their
 # surface; left in the scene they would turn it black. Remove them while baking.
 hidden=[o for o in objects if all(s.material and s.material.name in clear+decals for s in o.material_slots)]
 baked=[o for o in objects if o not in hidden]
 for o in objects:
  if not o.data.uv_layers:o.data.uv_layers.new(name='UVMap')
  o.data.uv_layers.active=o.data.uv_layers.new(name=AO_UV)
 def unwrap(pack):
  bpy.ops.object.select_all(action='DESELECT')
  for o in objects:o.select_set(True)
  bpy.context.view_layer.objects.active=objects[0]
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
  bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0 if pack else .002,area_weight=0,correct_aspect=False,scale_to_bounds=False)
  if pack:bpy.ops.uv.pack_islands(rotate=True,margin_method='FRACTION',margin=12/size)
  bpy.ops.object.mode_set(mode='OBJECT')
 unwrap(True);packing='pack_islands';low,high,coverage=ao_uv_layout(objects)
 # pack_islands sometimes collapses islands outside the image; fall back to Smart Project spacing.
 if low<-.001 or high>1.001 or coverage<.3:
  unwrap(False);packing='smart_project margin (pack_islands left islands outside the image)';low,high,coverage=ao_uv_layout(objects)
 assert low>=-.001 and high<=1.001 and coverage>=.3,f'AO atlas unusable: UV {low:.3f}..{high:.3f}, coverage {coverage:.2f}'
 image=bpy.data.images.new('ibm5100 ambient occlusion',size,size,alpha=False);image.colorspace_settings.name='Non-Color'
 group=gltf_output_group()
 for m in materials:
  nodes,links=m.node_tree.nodes,m.node_tree.links
  uv=nodes.new('ShaderNodeUVMap');uv.uv_map=AO_UV
  tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.name='baked ambient occlusion'
  links.new(uv.outputs['UV'],tex.inputs['Vector']);nodes.active=tex
  if m.name in decals or m.name in clear:continue
  split=nodes.new('ShaderNodeSeparateColor');node=nodes.new('ShaderNodeGroup');node.node_tree=group
  links.new(tex.outputs['Color'],split.inputs['Color']);links.new(split.outputs['Red'],node.inputs['Occlusion'])
 # Temporary ground darkens the base where it meets the table.
 bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,box_bounds[2][0]-.01));ground=bpy.context.object;ground.dimensions=(4,4,.02)
 ground.data.materials.append(mat('ao ground',(.5,.5,.5)))
 scene.world=scene.world or bpy.data.worlds.new('ambient occlusion bake');scene.world.light_settings.distance=distance
 scene.render.engine='CYCLES';scene.cycles.samples=samples
 if a.device=='OPTIX':
  prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  scene.cycles.device='GPU'
 homes={o:list(o.users_collection) for o in hidden}
 for o,cols in homes.items():
  for c in cols:c.objects.unlink(o)
 bpy.ops.object.select_all(action='DESELECT')
 for o in baked:o.select_set(True)
 bpy.context.view_layer.objects.active=baked[0]
 bpy.ops.object.bake(type='AO',margin=4,use_clear=True,target='IMAGE_TEXTURES')
 for o,cols in homes.items():
  for c in cols:c.objects.link(o)
 bpy.data.objects.remove(ground,do_unlink=True)
 for o in objects:o.data.uv_layers.active=o.data.uv_layers[0]
 path=out/'ibm5100-clean-ao.jpg';image.file_format='JPEG'
 image.save(filepath=str(path),quality=int(os.environ.get('AO_QUALITY','88')))
 saved=bpy.data.images.load(str(path));saved.colorspace_settings.name='Non-Color';saved.pack()
 for m in materials:m.node_tree.nodes['baked ambient occlusion'].image=saved
 bpy.data.images.remove(image)
 return {'image':path.name,'size_px':size,'jpeg_bytes':path.stat().st_size,'samples':samples,'distance_m':distance,'uv_map':AO_UV,'texcoord':1,'ground_plane':True,'decal_area_share_below':decal_share,'decals_without_occlusion':decals,'clear_without_occlusion':clear,'removed_while_baking':sorted(o.name for o in hidden),'uv_packing':packing,'uv_coverage':round(coverage,3),'source':'ported from console-3D scripts/console_scene.py bake_ao'}
ambient_occlusion=bake_ao(hardware,original_bounds) if os.environ.get('BAKE_AO','1')=='1' else None
bpy.ops.object.select_all(action='DESELECT')
for o in hardware:o.select_set(True)
cartridge_node.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/'ibm5100-clean.glb'),use_selection=True,export_extras=True)
bpy.ops.wm.obj_export(filepath=str(out/'ibm5100-clean.obj'),export_selected_objects=True)
# Independent export round trip: bounds and semantic identities must survive.
scene=bpy.context.scene;test=bpy.data.scenes.new('round-trip check');bpy.context.window.scene=test
# The importer reuses a 'glTF Material Output' group by name and expects all its inputs; ours has only Occlusion.
occlusion_group=bpy.data.node_groups.get('glTF Material Output')
if occlusion_group:occlusion_group.name='glTF Material Output (export)'
bpy.ops.import_scene.gltf(filepath=str(out/'ibm5100-clean.glb'))
imported=[o for o in test.objects if o.type=='MESH'];bpy.context.view_layer.update();new_bounds=bounds(imported)
assert {o.get('semantic_name') for o in imported}=={o.name for o in hardware}
assert max(abs(original_bounds[i][j]-new_bounds[i][j]) for i in range(3) for j in range(2))<.0001
bpy.context.window.scene=scene
for o in list(test.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.scenes.remove(test)
if occlusion_group:occlusion_group.name='glTF Material Output'

# Render-only light gray tabletop and neutral studio, excluded from the GLB.
scene.render.engine='CYCLES';scene.cycles.samples=a.samples;scene.cycles.use_denoising=True
scene.render.use_freestyle=False
scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-1.3
if a.device=='OPTIX':
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 assert any(d.type=='OPTIX' for d in prefs.devices),'OptiX unavailable'
 for d in prefs.devices:d.use=d.type=='OPTIX'
 scene.cycles.device='GPU'
scene.render.resolution_x=1200;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.world=bpy.data.worlds.new('neutral photographic studio');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.21,.24,.28,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
box('render only light gray tabletop',(0,0,-.013),(200,200,.02),mat('light gray tabletop',(.42,.44,.45),.68),0)
for name,loc,power,size in [('key',(.45,-.65,1.2),85,.9),('fill',(-.7,-.3,.7),55,.8),('rim',(.2,.7,1.0),100,.7)]:
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
 light=bpy.data.objects.new(name,data);scene.collection.objects.link(light);light.location=loc;light.rotation_euler=(Vector((0,0,.09))-light.location).to_track_quat('-Z','Y').to_euler()
views=[('overview',(.68,-.95,.64),(0,-.015,.095),53),('front',(0,-1.05,.43),(0,-.12,.105),58),('left',(-.68,-.95,.64),(0,-.015,.095),53),('right',(.68,-.95,.64),(0,-.015,.095),53),('top',(0,-.02,1.35),(0,-.02,.04),44),('detail',(.32,-.62,.38),(0,-.17,.095),58),('keyboard-layout',(0,-.21,.70),(0,-.21,.05),50),('power-switch',(-.026,-.325+FRONT_SHIFT,.176),(-.026,front_y(-.125+FRONT_ASSEMBLY_SETBACK+FRONT_SHIFT,.1295),.1295),70)]
for name,loc,aim,lens in views:
 data=bpy.data.cameras.new(name);cam=bpy.data.objects.new(name,data);scene.collection.objects.link(cam);cam.location=loc;cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler();data.lens=lens
 scene.camera=cam;scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'ibm5100-clean.blend'))
report={'variant':'IBM 5100, APL/BASIC Model C exterior study','dimensions_m':[b[1]-b[0] for b in original_bounds],'bounds_m':original_bounds,'logical_parts':logical,'mesh_count':len(hardware),'keycaps':keycount,'triangles':sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in hardware),'glb_round_trip':'semantic names and bounds passed','screen':{'material':SCREEN_MATERIAL,'mesh':SCREEN_MATERIAL+' assembly','uv':'TEXCOORD_0 spans 0..1; u left to right, v bottom to top in Blender convention (same as the 3279 screen)','visible_mm':[round(1000*(max(v.co.x for v in crt.data.vertices)-min(v.co.x for v in crt.data.vertices)),1),round(1000*(max(v.co.z for v in crt.data.vertices)-min(v.co.z for v in crt.data.vertices)),1)]},'ambient_occlusion':ambient_occlusion,'device':a.device,'samples':a.samples,'reference':'references/ibm5100-front.jpg; UvA IBM 5100 catalogue and keyboard photograph; Museums Victoria ST 38310 envelope','power_switch':power_switch_spec,'keypad_layout':keypad_layout,'presentation_palette':palette,'front_rake_degrees':FRONT_RAKE_DEG,'crt_glass_recess_mm':[10.5,15.0],'bezel_projection_mm':-1000*FRONT_ASSEMBLY_SETBACK,'front_assembly_setback_mm':1000*FRONT_ASSEMBLY_SETBACK,'front_shift_mm':1000*FRONT_SHIFT,'keyboard_depth_scale':round(KB_SCALE,4),'deck_slope':DECK_SLOPE,'top_slope':TOP_SLOPE,'rear_height_mm':round(1000*top_z(.291),1),'keyboard_plane_lift_mm':1000*KEYBOARD_PLANE_LIFT,'cartridge_thickness_scale':CARTRIDGE_THICKNESS_SCALE,'cartridge_height_mm':40.25,'cartridge_node':CARTRIDGE_NODE,'cartridge_front_proud_mm':round(1000*(-.1311-CARTRIDGE_FRONT_Y),1),'remaining_mismatches':['Front rake is photo-estimated at 8 degrees, not measured','Six main gray keys identified in photos; requested seventh main gray key needs identification; full APL legends incomplete','Three upper switches with a blank second section, as the mfk-bern photo shows; the IBM Model C drawing has a fourth (BASIC/APL) switch there','Rear fittings and exact vent count/depth provisional','No measured surface radii; photo-led cabinet and key spacing']}
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS clean IBM 5100:',json.dumps(report))
