"""Blender side of the spot-the-differences renders: one GLB, one photo-matched camera.

blender --background --factory-startup --python spot_render_blender.py -- GLB OUT.png JOB.json
JOB.json: {"width", "height", "camera", "device", "samples", "hide", "lenient"}. `hide` lists
named parts (glTF nodes) to leave out, with everything under them, when the
photo shows less than the model: they are neither rendered nor framed.
`frame` optionally lists the parts the camera frames, when merged meshes
make hiding alone leave the framing box too large. The
camera is either

  explicit:  {"location": [x,y,z], "rotation_matrix": 3x3 | "target": [x,y,z], "lens": mm}
  orbit:     {"azimuth": deg, "elevation": deg, "lens": mm, "roll": deg,
              "fill": .85, "fill_axis": "width"|"height", "at": [u, v],
              "target": [dx,dy,dz]}

  exact:     {"exact": <OUT.png.camera.json of an earlier render>}, the same
             camera again, for the same view of another revision of the model

in Blender coordinates (Z up, the model's front toward -Y). Orbit azimuth 0
looks at the front; positive moves the camera toward the model's right-hand
side as seen from the front (+X). Elevation is degrees above horizontal; roll
turns the image. The camera aims at the bounds' center plus `target` (meters),
backs off until the projected bounding box covers `fill` of the frame's width
(or height), and shifts the lens so the box's center lands at `at`: image
fractions from the left and from the top, default the middle. Both are easy to
read off a photo. Lens is the focal length on a 36 mm-wide sensor. The film is
transparent; the caller adds the background.
"""
import json
import math
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

glb, out, job_path = sys.argv[sys.argv.index('--')+1:][:3]
job = json.load(open(job_path))
spec = job['camera']

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
hide = set(job.get('hide', []))
def hidden(o):
    while o:
        if o.name in hide:
            return True
        o = o.parent
    return False
# lenient: an older revision may lack a part named for the newer one.
missing = hide - {o.name for o in bpy.context.scene.objects}
if missing and not job.get('lenient'):
    raise SystemExit(f'hide: no part named {sorted(missing)}')
for o in bpy.context.scene.objects:
    # glTF extras {"hidden": true} (optional parts such as loaded paper) import as a custom property.
    if hidden(o) or o.get('hidden'):
        o.hide_render = True
frame = set(job.get('frame', []))
def framed(o):
    while o:
        if o.name in frame:
            return True
        o = o.parent
    return not frame
missing = frame - {o.name for o in bpy.context.scene.objects}
if missing and not job.get('lenient'):
    raise SystemExit(f'frame: no part named {sorted(missing)}')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render and framed(o)]
corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low = Vector([min(c[i] for c in corners) for i in range(3)])
high = Vector([max(c[i] for c in corners) for i in range(3)])
center, size = (low+high)/2, high-low
box = [Vector((x, y, z)) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]

scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = job['width'], job['height']
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
transforms = [i.identifier for i in type(scene.view_settings).bl_rna.properties['view_transform'].enum_items]
scene.view_settings.view_transform = 'AgX' if 'AgX' in transforms else 'Filmic'

data = bpy.data.cameras.new('photo match')
data.type, data.lens, data.sensor_width, data.sensor_fit = 'PERSP', spec.get('lens', 50), 36, 'HORIZONTAL'
data.clip_start, data.clip_end = size.length/500, size.length*400
cam = bpy.data.objects.new('photo match', data)
scene.collection.objects.link(cam)
scene.camera = cam

if 'exact' in spec:
    e = spec['exact']
    cam.location = e['position']
    forward = (Vector(e['target'])-Vector(e['position'])).normalized()
    right = forward.cross(Vector(e['up'])).normalized()
    cam.rotation_euler = Matrix((right, right.cross(forward), -forward)).transposed().to_euler()
    horizontal = 2*math.atan(math.tan(math.radians(e['fov_vertical_deg'])/2)*job['width']/job['height'])
    data.lens = data.sensor_width/2/math.tan(horizontal/2)
    data.shift_x, data.shift_y = e['shift']
elif 'location' in spec:
    cam.location = spec['location']
    if 'rotation_matrix' in spec:
        cam.rotation_euler = Matrix(spec['rotation_matrix']).to_euler()
    else:
        cam.rotation_euler = (Vector(spec['target'])-cam.location).to_track_quat('-Z', 'Y').to_euler()
else:
    az, el = math.radians(spec.get('azimuth', 0)), math.radians(spec.get('elevation', 20))
    aim = center + Vector(spec.get('target', (0, 0, 0)))
    direction = Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el)))
    # Look-at with the world's Z as up; looking (nearly) straight down, the
    # model's back (+Y) is up instead, so a top view is never spun.
    forward = -direction
    hint = Vector((0, 0, 1)) if abs(forward.z) < .99 else Vector((0, 1, 0))
    right = forward.cross(hint).normalized()
    upward = right.cross(forward)
    look = Matrix((right, upward, -forward)).transposed() @ Matrix.Rotation(math.radians(spec.get('roll', 0)), 3, 'Z')
    axis = 1 if spec.get('fill_axis') == 'height' else 0

    def project(distance):
        cam.location = aim + direction*distance
        cam.rotation_euler = look.to_euler()
        bpy.context.view_layer.update()
        return [world_to_camera_view(scene, cam, c) for c in box]

    def cover(distance):
        values = [p[axis] for p in project(distance)]
        return max(values)-min(values)

    near, far = size.length*.2, size.length*200
    for _ in range(60):                                  # coverage falls with distance
        mid = math.sqrt(near*far)
        near, far = (mid, far) if cover(mid) > spec.get('fill', .85) else (near, mid)
    points = project(far)
    u = (min(p[0] for p in points)+max(p[0] for p in points))/2
    v = (min(p[1] for p in points)+max(p[1] for p in points))/2
    at = spec.get('at', (.5, .5))
    longest = max(job['width'], job['height'])
    data.shift_x = (u-at[0])*job['width']/longest
    data.shift_y = (v-(1-at[1]))*job['height']/longest

# The camera for the interactive viewer, beside the render: where it is, the
# point it orbits (the aim, or for a fixed camera the point on its view ray
# nearest the model's center), its up, vertical field of view and lens shift.
bpy.context.view_layer.update()
rotation = cam.matrix_world.to_3x3()
forward, up = -(rotation @ Vector((0, 0, 1))), rotation @ Vector((0, 1, 0))
if 'exact' in spec:
    orbit_target = Vector(spec['exact']['target'])
elif 'location' not in spec:
    orbit_target = aim
else:
    orbit_target = cam.location + forward*(center-cam.location).dot(forward)
horizontal = 2*math.atan(data.sensor_width/2/data.lens)
vertical = 2*math.atan(math.tan(horizontal/2)*job['height']/job['width'])
json.dump({'position': list(cam.location), 'target': list(orbit_target), 'up': list(up),
           'fov_vertical_deg': math.degrees(vertical), 'shift': [data.shift_x, data.shift_y],
           'bounds': [list(low), list(high)]}, open(out+'.camera.json', 'w'))

# Even studio light: soft gray world plus a key from the camera's upper left.
world = bpy.data.worlds.new('spot')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.62, .63, .64, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
scene.world = world
sun = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN'))
sun.data.energy, sun.data.angle = 2.5, math.radians(8)
view = cam.matrix_world.to_3x3()
sun.rotation_euler = (view @ Vector((.45, -.6, -1))).normalized().to_track_quat('-Z', 'Y').to_euler()
scene.collection.objects.link(sun)

scene.render.engine = 'CYCLES'
scene.cycles.samples = int(job.get('samples', 96))
scene.cycles.use_denoising = True
device = job.get('device', 'CPU')
if device != 'CPU':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = device
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print('SPOT rendered', out, 'bounds', [round(v, 3) for v in low], [round(v, 3) for v in high])
