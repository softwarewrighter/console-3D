"""Blender side of the edge-walk audit: part IDs, depth, normals and a shaded
render of one GLB from one photo-matched camera, all pixel-aligned with the
spot comparison's photo.

  blender --background --factory-startup -noaudio --python-exit-code 1 \
      --python scripts/edge_audit/render_ids.py -- GLB OUT_DIR VIEW JOB.json

(audit.py runs this through scripts/gpu_slot.py.) JOB.json:
  {"width", "height", "camera": {"exact": {...}}, "hide": [...], "device": "CPU"|"METAL",
   "shaded_samples": 24, "lenient": false}

The camera code is the `exact` branch of spot_render_blender.py, duplicated
here so that file stays untouched. Writes into OUT_DIR:
  <view>-ids.npy      int32 HxW, 0 = background, else a part id
  <view>-ids.png      the same, each id in a unique flat colour (no anti-aliasing)
  <view>-ids.json     {"parts": {id: {color, part, mesh, group, material, semantic, bbox}}, "camera": ...}
  <view>-depth.npy    float32 HxW camera-space Z (m), inf for background
  <view>-normal.npy   float16 HxWx3 world-space true face normals
  <view>-shaded.png   the model with its own materials (Cycles), for report crops

Parts: the builds join many named boxes into one mesh per material and keep the
names, in join order, in the mesh's `semantic_parts` extra. Welded loose
islands come out in that same face order, so when the counts agree each island
gets its own name and id; otherwise the whole mesh keeps one id and lists the
candidates.
"""
import json
import math
import struct
import sys
import zlib
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

glb, out_dir, view, job_path = sys.argv[sys.argv.index('--')+1:][:4]
out = Path(out_dir)
out.mkdir(parents=True, exist_ok=True)
job = json.load(open(job_path))
W, H = job['width'], job['height']

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scene = bpy.context.scene

hide = set(job.get('hide', []))
missing = hide - {o.name for o in scene.objects}
if missing and not job.get('lenient'):
    raise SystemExit(f'hide: no part named {sorted(missing)}')


def hidden(o):
    while o:
        if o.name in hide:
            return True
        o = o.parent
    return False


def group_of(o):
    """The named group under the root (e.g. '029 right card hopper and throat')."""
    chain = []
    while o:
        chain.append(o.name)
        o = o.parent
    return chain[-2] if len(chain) >= 3 else (chain[-1] if len(chain) == 2 else '')


for o in scene.objects:
    if hidden(o) or o.get('hidden'):
        o.hide_render = True

# --- part ids: one per welded island when the semantic names line up -------
parts = {}
next_id = 1


def islands(o):
    """Face -> island index, islands numbered in face order (positions welded)."""
    me = o.data
    n = len(me.vertices)
    co = np.empty(n*3, np.float32)
    me.vertices.foreach_get('co', co)
    key = np.round(co.reshape(-1, 3)/1e-5).astype(np.int64)
    _, weld = np.unique(key, axis=0, return_inverse=True)
    weld = weld.ravel()
    parent = np.arange(weld.max()+1 if n else 0)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    loops = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', loops)
    starts = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get('loop_start', starts)
    totals = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get('loop_total', totals)
    for s, t in zip(starts, totals):
        vs = weld[loops[s:s+t]]
        r0 = find(vs[0])
        for v in vs[1:]:
            r = find(v)
            if r != r0:
                lo, hi = min(r, r0), max(r, r0)
                parent[hi] = lo
                r0 = lo
    roots = [find(weld[loops[s]]) for s in starts]
    order, lab = {}, []
    for r in roots:
        lab.append(order.setdefault(r, len(order)))
    return np.array(lab, np.int32), len(order)


rng = np.random.default_rng(29)
used_colors = {(0, 0, 0)}


def color():
    while True:
        c = tuple(int(v) for v in rng.integers(30, 256, 3))
        if c not in used_colors:
            used_colors.add(c)
            return c


meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
for o in meshes:
    names = json.loads(o.get('semantic_parts', '[]')) if o.get('semantic_parts') else []
    lab, k = islands(o) if len(o.data.polygons) else (np.zeros(0, np.int32), 0)
    # k == len(names): one name per island. k < len(names): some touching parts
    # welded into one island; island i then holds a run of names starting
    # between i and i + (len(names) - k), so it is labelled with that window.
    per_island = bool(names) and 1 < k <= len(names)
    spare = len(names)-k
    mw = o.matrix_world
    co = np.array([mw @ v.co for v in o.data.vertices]) if len(o.data.vertices) else np.zeros((0, 3))
    loops = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get('vertex_index', loops)
    starts = np.empty(len(o.data.polygons), np.int32)
    o.data.polygons.foreach_get('loop_start', starts)
    totals = np.empty(len(o.data.polygons), np.int32)
    o.data.polygons.foreach_get('loop_total', totals)
    material = o.data.materials[0].name if o.data.materials and o.data.materials[0] else ''
    ids = np.zeros(len(o.data.polygons), np.int32)
    units = range(k) if per_island else [None]
    for i in units:
        sel = (lab == i) if i is not None else np.ones(len(o.data.polygons), bool)
        vidx = np.unique(np.concatenate([loops[s:s+t] for s, t in zip(starts[sel], totals[sel])])) if sel.any() else []
        pts = co[vidx] if len(vidx) else co
        pid = next_id
        next_id += 1
        ids[sel] = pid
        r, g, b = color()
        cands = names[i:i+spare+1] if i is not None else names
        parts[pid] = {'color': f'#{r:02x}{g:02x}{b:02x}', 'rgb': [r, g, b],
                      'part': ' or '.join(cands) if i is not None else (names[0] if len(names) == 1 else o.name),
                      'mesh': o.name, 'group': group_of(o), 'material': material,
                      'semantic': cands, 'exact_name': i is not None and spare == 0 or len(names) == 1,
                      'bbox': [np.round(pts.min(0), 4).tolist(), np.round(pts.max(0), 4).tolist()] if len(pts) else None}
    attr = o.data.attributes.new('audit_part', 'FLOAT', 'FACE')
    attr.data.foreach_set('value', ids.astype(np.float32))
if next_id > 2**24:
    raise SystemExit('too many parts for an exact float id')

# --- camera: the `exact` branch of spot_render_blender.py --------------------
e = job['camera']['exact']
data = bpy.data.cameras.new('photo match')
data.type, data.sensor_width, data.sensor_fit = 'PERSP', 36, 'HORIZONTAL'
data.clip_start, data.clip_end = .005, 500
cam = bpy.data.objects.new('photo match', data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = e['position']
forward = (Vector(e['target'])-Vector(e['position'])).normalized()
right = forward.cross(Vector(e['up'])).normalized()
cam.rotation_euler = Matrix((right, right.cross(forward), -forward)).transposed().to_euler()
horizontal = 2*math.atan(math.tan(math.radians(e['fov_vertical_deg'])/2)*W/H)
data.lens = data.sensor_width/2/math.tan(horizontal/2)
data.shift_x, data.shift_y = e['shift']

scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.engine = 'CYCLES'
device = job.get('device', 'CPU')
if device != 'CPU':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = device
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'

# --- shaded render, lit like spot_render_blender.py --------------------------
if job.get('shaded_samples', 24) > 0:
    transforms = [i.identifier for i in type(scene.view_settings).bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = 'AgX' if 'AgX' in transforms else 'Filmic'
    world = bpy.data.worlds.new('spot')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.62, .63, .64, 1)
    scene.world = world
    sun = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN'))
    sun.data.energy, sun.data.angle = 2.5, math.radians(8)
    bpy.context.view_layer.update()
    sun.rotation_euler = (cam.matrix_world.to_3x3() @ Vector((.45, -.6, -1))).normalized().to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(sun)
    scene.cycles.samples = int(job['shaded_samples'])
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = str(out/f'{view}-shaded.png')
    bpy.ops.render.render(write_still=True)

# --- flat emission passes: exact ids, depth, normals --------------------------
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure, scene.view_settings.gamma = 0, 1
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.cycles.pixel_filter_type = 'BOX'
scene.cycles.filter_width = .01
scene.cycles.max_bounces = 0
scene.cycles.use_adaptive_sampling = False
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '32'
if scene.world:
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
for o in scene.objects:
    if o.type == 'LIGHT':
        o.hide_render = True


def emission_material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 1
    outn = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], outn.inputs['Surface'])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(comb.outputs[0], em.inputs['Color'])
    build(nt, comb)
    return m


def ids_depth(nt, comb):
    a = nt.nodes.new('ShaderNodeAttribute')
    a.attribute_type, a.attribute_name = 'GEOMETRY', 'audit_part'
    nt.links.new(a.outputs['Fac'], comb.inputs['X'])
    c = nt.nodes.new('ShaderNodeCameraData')
    nt.links.new(c.outputs['View Z Depth'], comb.inputs['Y'])


def normals(nt, comb):
    g = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(g.outputs['True Normal'], sep.inputs[0])
    for axis in 'XYZ':
        nt.links.new(sep.outputs[axis], comb.inputs[axis])


def render_exr(material, name):
    bpy.context.view_layer.material_override = material
    path = out/f'{view}-{name}.exr'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = 'Non-Color'
    px = np.empty(W*H*4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    path.unlink()
    return px.reshape(H, W, 4)[::-1]


a = render_exr(emission_material('audit ids', ids_depth), 'idz')
alpha = a[..., 3] > .5
ids = np.where(alpha, np.rint(a[..., 0]), 0).astype(np.int32)
bad = alpha & (np.abs(a[..., 0]-ids) > 1e-3)
if bad.mean() > 1e-4:
    raise SystemExit(f'id pass not exact on {bad.mean():.2%} of pixels')
depth = np.where(alpha & (ids > 0), a[..., 1], np.inf).astype(np.float32)
n = render_exr(emission_material('audit normals', normals), 'normal')
np.save(out/f'{view}-ids.npy', ids)
np.save(out/f'{view}-depth.npy', depth)
np.save(out/f'{view}-normal.npy', n[..., :3].astype(np.float16))

# ids.png, written by hand so no colour management touches the values.
lut = np.zeros((next_id, 3), np.uint8)
for pid, p in parts.items():
    lut[pid] = p['rgb']
rgb = lut[ids]
raw = b''.join(b'\x00'+row.tobytes() for row in rgb)


def chunk(tag, body):
    return struct.pack('>I', len(body))+tag+body+struct.pack('>I', zlib.crc32(tag+body) & 0xffffffff)


(out/f'{view}-ids.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
                                    + chunk(b'IDAT', zlib.compress(raw, 6))+chunk(b'IEND', b''))
seen = set(np.unique(ids).tolist())
fp = (H/2)/math.tan(math.radians(e['fov_vertical_deg'])/2)
json.dump({'glb': glb, 'view': view, 'width': W, 'height': H, 'camera': e, 'focal_px': fp,
           'parts': {str(k): dict(v, visible=k in seen) for k, v in parts.items()}},
          open(out/f'{view}-ids.json', 'w'), indent=1)
print('AUDIT ids', view, len(parts), 'parts', len(seen)-1, 'visible')
