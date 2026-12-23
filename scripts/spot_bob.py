#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.26", "pillow>=11", "scipy>=1.11"]
# ///
"""Bob (Metal path tracer) renders of the spot-the-differences views.

Usage: spot_bob.py [--all] [--spp N] [--cpu] [--force] [--manifest PATH] [--no-manifest] [ONLY ...]
ONLY is a model id (029) or model/comparison (029/lcm); --all (or nothing) does
every model in spot/web/data/manifest.json. For each comparison it reads what
scripts/spot_render.py wrote under spot/web/data/<model>/, the GLB, <view>-camera.json
(the exact Blender camera, Z up, front -Y) and the view's hide list, and writes

  <model>/<view>-bob.jpg    the model rendered by Bob from the same camera, the
                            photo's size, pixel-aligned with <view>-model.jpg
  <model>/<view>-bob.json   what it was made from (GLB and camera hashes, cache
                            key, render time, alignment against <view>-model.jpg)

then adds "bob" and "bob_ms" to the view's manifest entry (with --no-manifest,
only the files: scripts/spot_render.py adds the fields when it writes the
manifest itself). Work files go to work/spot-bob/<model>/: the parts as OBJ
(world coordinates, Blender orientation), the .pipe scenes, the raw renders and
<view>-check.jpg, the Blender render's edges (cyan) over Bob's (red).

How the GLB becomes a Bob scene:
  * Nodes are flattened to world space and turned Z up; the hide list (a node
    and everything under it) and glTF extras {"hidden": true} (the node alone)
    leave parts out, exactly as scripts/spot_render_blender.py does.
  * Primitives are grouped by material into one OBJ each, with normals.
  * Bob's Metal backend cannot map pictures by UV, so each base-colour texture
    is turned into geometry: its texels are reduced to a few colours and every
    run of one colour along a texel row becomes a quad on the textured surface
    (transparent texels of blended decals, such as key legends, are left out).
  * The baked ambient-occlusion maps are not used: Bob traces occlusion itself,
    and the Blender spot render does not apply them either.
  * Light follows spot_render_blender.py: a soft gray world and a sun from the
    camera's upper left, AgX tone mapping, transparent film on the same gray.

The camera: Bob's camera has no roll and no lens shift. The scene is moved and
turned so the photo camera sits at the origin looking along +Y with its up on
+Z; Bob renders a larger canvas (or, for a very large shift, a camera turned
toward the shifted frame) at the same focal length in pixels, and the frame is
cut out of it (a translation, or a homography for the turned camera).

Cache: a view is skipped when its key (GLB sha256, camera, hide list, size,
samples, this script's VERSION) matches its <view>-bob.json and the JPEG exists.
"""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from scipy import ndimage

VERSION = 1
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'spot/web/data'
WORK = ROOT/'work/spot-bob'
LOCK = ROOT/'work/spot/manifest.lock'
BACKGROUND = (201, 205, 208)
# Larger canvases than this many times the frame's area use a turned camera instead.
CANVAS_LIMIT = 3.0
# A render whose edges lie this far off the Blender render's is not listed: the
# GLB in data/ and <view>-model.jpg are then of different revisions (a render in progress).
ALIGNED_SHIFT_PX, ALIGNED_SHARE = 2.0, .7
TEXTURE_COLOURS = 8
TEXTURE_MAX = 1024


def log(*a):
    print(*a, flush=True)


def bob_binary():
    for c in (os.environ.get('BOB'), shutil.which('bob'), str(Path.home()/'.local/bin/bob')):
        if c and Path(c).is_file():
            return c
    return None


# ---------------------------------------------------------------- colour


def srgb(lin):
    lin = np.clip(np.asarray(lin, float), 0, 1)
    return np.where(lin <= .0031308, lin*12.92, 1.055*lin**(1/2.4)-.055)


def linear(s):
    s = np.asarray(s, float)
    return np.where(s <= .04045, s/12.92, ((s+.055)/1.055)**2.4)


# ---------------------------------------------------------------- GLB


COMPONENT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read_glb(path):
    b = path.read_bytes()
    magic, _, length = struct.unpack_from('<4sII', b, 0)
    if magic != b'glTF':
        raise ValueError('not a GLB')
    off, gltf, binary = 12, None, b''
    while off < length:
        size, kind = struct.unpack_from('<II', b, off)
        off += 8
        if kind == 0x4E4F534A:
            gltf = json.loads(b[off:off+size])
        elif kind == 0x004E4942:
            binary = b[off:off+size]
        off += size
    if gltf.get('extensionsRequired'):
        raise ValueError(f"needs {gltf['extensionsRequired']}")
    return gltf, binary


def accessor(g, binary, index):
    a = g['accessors'][index]
    if 'sparse' in a:
        raise ValueError('sparse accessors are not supported')
    dt, n, count = np.dtype(COMPONENT[a['componentType']]), WIDTH[a['type']], a['count']
    if 'bufferView' not in a:
        return np.zeros((count, n), np.float32)
    view = g['bufferViews'][a['bufferView']]
    start = view.get('byteOffset', 0)+a.get('byteOffset', 0)
    stride = view.get('byteStride', dt.itemsize*n)
    out = np.ndarray((count, n), dt, buffer=binary, offset=start, strides=(stride, dt.itemsize)).copy()
    if a.get('normalized') and dt.kind in 'iu':
        out = out.astype(np.float64)/np.iinfo(dt).max
    return out.astype(np.float64) if dt.kind == 'f' or a.get('normalized') else out


def node_matrix(node):
    if 'matrix' in node:
        return np.array(node['matrix'], float).reshape(4, 4).T
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    rot = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                    [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                    [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    m = np.eye(4)
    m[:3, :3] = rot*np.array(node.get('scale', [1, 1, 1]))
    m[:3, 3] = node.get('translation', [0, 0, 0])
    return m


# glTF (Y up, front +Z) to Blender (Z up, front -Y).
TO_BLENDER = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)


def visible_primitives(g, binary, hide):
    """(node name, world matrix (Blender axes), primitive) for every primitive the Blender render shows."""
    names = {n.get('name', f'Node_{i}') for i, n in enumerate(g['nodes'])}
    missing = sorted(set(hide)-names)
    if missing:
        log(f'    hide: no part named {missing} (left as is)')
    out = []

    def walk(i, parent, hidden):
        node = g['nodes'][i]
        name = node.get('name', f'Node_{i}')
        world = parent @ node_matrix(node)
        hidden = hidden or name in hide
        # Blender hides an extras-hidden object itself, not its children.
        own = hidden or bool(node.get('extras', {}).get('hidden'))
        if 'mesh' in node and not own:
            for p in g['meshes'][node['mesh']]['primitives']:
                out.append((name, TO_BLENDER @ world, p))
        for c in node.get('children', []):
            walk(c, world, hidden)

    for i in g['scenes'][g.get('scene', 0)]['nodes']:
        walk(i, np.eye(4), False)
    return out


def image(g, binary, index):
    im = g['images'][index]
    if 'bufferView' not in im:
        raise ValueError('external images are not supported')
    v = g['bufferViews'][im['bufferView']]
    start = v.get('byteOffset', 0)
    return Image.open(io.BytesIO(binary[start:start+v['byteLength']])).convert('RGBA')


# ---------------------------------------------------------------- materials


def material_params(m):
    """Bob mat() arguments for a glTF material (colour as linear RGB, for tinting)."""
    pbr = m.get('pbrMetallicRoughness', {})
    base = list(pbr.get('baseColorFactor', [1, 1, 1, 1]))
    ext = m.get('extensions', {})
    p = {'color': base[:3], 'metallic': pbr.get('metallicFactor', 1.0), 'roughness': pbr.get('roughnessFactor', 1.0)}
    if m.get('alphaMode') == 'BLEND' and base[3] < .999:
        p['alpha'] = base[3]
    emissive = m.get('emissiveFactor', [0, 0, 0])
    if max(emissive) > 0:
        p['emissive'] = emissive
        p['emission'] = ext.get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1.0)
    if 'KHR_materials_transmission' in ext:
        t = ext['KHR_materials_transmission'].get('transmissionFactor', 0)
        if t > 0:
            p['transmission'] = t
            p['ior'] = ext.get('KHR_materials_ior', {}).get('ior', 1.5)
    if 'KHR_materials_clearcoat' in ext:
        c = ext['KHR_materials_clearcoat'].get('clearcoatFactor', 0)
        if c > 0:
            p['clearcoat'] = c
    return p


def mat_call(p):
    def rgb(v):
        return '({:.4f},{:.4f},{:.4f})'.format(*srgb(v))
    args = [f"color={rgb(p['color'])}", f"metallic={p['metallic']:.3f}", f"roughness={max(p['roughness'], .02):.3f}"]
    for k in ('alpha', 'transmission', 'ior', 'clearcoat', 'emission'):
        if k in p:
            args.append(f'{k}={p[k]:.3f}')
    if 'emissive' in p:
        args.append(f"emissive={rgb(p['emissive'])}")
    return 'mat(' + ', '.join(args + ['wear=0', 'round=0']) + ')'


def palette(img, blended):
    """Texel labels (H, W; -1 transparent) and their linear colours, at most TEXTURE_COLOURS."""
    if max(img.size) > TEXTURE_MAX:
        s = TEXTURE_MAX/max(img.size)
        img = img.resize((max(1, round(img.width*s)), max(1, round(img.height*s))), Image.BOX)
    a = np.asarray(img)
    opaque = a[..., 3] >= 128 if blended else np.ones(a.shape[:2], bool)
    if not opaque.any():
        return np.full(a.shape[:2], -1), np.zeros((0, 3))
    rgb = a[..., :3].copy()
    rgb[~opaque] = rgb[opaque].mean(0).astype(np.uint8)
    q = Image.fromarray(rgb).quantize(colors=TEXTURE_COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    labels = np.asarray(q).astype(np.int64)
    cols = np.array(q.getpalette()[:3*TEXTURE_COLOURS], float).reshape(-1, 3)/255
    labels[~opaque] = -1
    return labels, linear(cols)


def rasterize(pos, uv, tris, labels):
    """Per label, quads (n, 4, 3) covering every run of equal texels on the textured triangles."""
    h, w = labels.shape
    out = {}
    for t in tris:
        P, T = pos[t], uv[t]*[w, h]
        e = np.array([T[1]-T[0], T[2]-T[0]])
        if abs(np.linalg.det(e)) < 1e-9:
            continue
        to3d = np.linalg.solve(e, np.array([P[1]-P[0], P[2]-P[0]]))  # texel offset -> 3D offset
        # Quads wind like the triangle they lie on: (x, y, y+1) runs one way in texel space.
        order = [0, 1, 2, 3] if np.linalg.det(e) > 0 else [0, 3, 2, 1]
        y0, y1 = math.floor(T[:, 1].min()), math.ceil(T[:, 1].max())
        for j in range(y0, y1):
            yc = j+.5
            xs = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                (xa, ya), (xb, yb) = T[a], T[b]
                if (ya <= yc < yb) or (yb <= yc < ya):
                    xs.append(xa+(yc-ya)*(xb-xa)/(yb-ya))
            if len(xs) < 2:
                continue
            i0, i1 = math.ceil(min(xs)-.5), math.floor(max(xs)-.5)
            if i1 < i0:
                continue
            cols = np.arange(i0, i1+1)
            row = labels[j % h][cols % w]
            cut = np.flatnonzero(np.diff(row))+1
            starts, ends = np.r_[0, cut], np.r_[cut, len(row)]
            for s, en in zip(starts, ends):
                k = int(row[s])
                if k < 0:
                    continue
                xa, xb = cols[s], cols[en-1]+1
                corners = np.array([[xa, j], [xb, j], [xb, j+1], [xa, j+1]], float)-T[0]
                out.setdefault(k, []).append((P[0]+corners@to3d)[order])
    return {k: np.array(v) for k, v in out.items()}


# ---------------------------------------------------------------- parts


def export_parts(glb, hide, folder):
    """OBJ per material (and per texture colour) in world coordinates, Blender axes. Returns [(obj, params)]."""
    done = folder/'parts.json'
    if done.is_file():
        return [(folder/o, p) for o, p in json.loads(done.read_text())]
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    g, binary = read_glb(glb)
    groups = {}  # material signature -> (params, [(v, n, f)])
    textures = {}
    skipped = set()

    def add(params, v, n, f):
        sig = json.dumps(params, sort_keys=True, default=lambda x: [round(float(y), 4) for y in x])
        groups.setdefault(sig, (params, []))[1].append((v, n, f))

    for name, world, prim in visible_primitives(g, binary, set(hide)):
        if prim.get('mode', 4) != 4:
            skipped.add(f'{name} (mode {prim.get("mode")})')
            continue
        pos = accessor(g, binary, prim['attributes']['POSITION'])[:, :3]
        pos = (np.c_[pos, np.ones(len(pos))] @ world.T)[:, :3]
        m3 = world[:3, :3]
        if 'NORMAL' in prim['attributes']:
            nrm = accessor(g, binary, prim['attributes']['NORMAL'])[:, :3] @ np.linalg.inv(m3)
            nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        else:
            nrm = None
        idx = (accessor(g, binary, prim['indices']).reshape(-1, 3) if 'indices' in prim
               else np.arange(len(pos)).reshape(-1, 3)).astype(np.int64)
        if np.linalg.det(m3) < 0:
            idx = idx[:, ::-1]
        m = g['materials'][prim['material']] if 'material' in prim else {}
        params = material_params(m)
        tex = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
        if tex is None:
            add(params, pos, nrm, idx)
            continue
        uv_name = f"TEXCOORD_{tex.get('texCoord', 0)}"
        source = g['textures'][tex['index']].get('source')
        if uv_name not in prim['attributes'] or source is None:
            add(params, pos, nrm, idx)
            continue
        blended = m.get('alphaMode', 'OPAQUE') in ('BLEND', 'MASK')
        key = (source, blended)
        if key not in textures:
            textures[key] = palette(image(g, binary, source), blended)
        labels, cols = textures[key]
        uv = accessor(g, binary, prim['attributes'][uv_name])[:, :2]
        for k, quads in rasterize(pos, uv, idx, labels).items():
            p = dict(params, color=list(np.asarray(params['color'])*cols[k]))
            n = len(quads)
            v = quads.reshape(-1, 3)
            f = np.concatenate([np.arange(n)[:, None]*4+[0, 1, 2], np.arange(n)[:, None]*4+[0, 2, 3]])
            add(p, v, None, f)
    if skipped:
        log(f'    skipped non-triangle primitives: {sorted(skipped)}')
    parts = []
    for i, (params, pieces) in enumerate(groups.values()):
        obj = folder/f'part{i:03d}.obj'
        with open(obj, 'w') as fh:
            smooth = all(n is not None for _, n, _ in pieces)
            for v, n, f in pieces:
                np.savetxt(fh, v, fmt='v %.6f %.6f %.6f')
                if smooth:
                    np.savetxt(fh, n, fmt='vn %.5f %.5f %.5f')
            off = 0
            for v, n, f in pieces:
                ff = f+off+1
                if smooth:
                    np.savetxt(fh, np.repeat(ff, 2, axis=1), fmt='f %d//%d %d//%d %d//%d')
                else:
                    np.savetxt(fh, ff, fmt='f %d %d %d')
                off += len(v)
        parts.append((obj.name, params))
    done.write_text(json.dumps(parts, default=lambda x: [float(y) for y in x]))
    return [(folder/o, p) for o, p in parts]


# ---------------------------------------------------------------- camera


def basis(cam):
    pos = np.array(cam['position'], float)
    f = np.array(cam['target'], float)-pos
    f /= np.linalg.norm(f)
    r = np.cross(f, cam['up'])
    r /= np.linalg.norm(r)
    return pos, np.array([r, f, np.cross(r, f)])  # rows: right, forward, up


def euler_xyz(m):
    """Bob's rot(rx, ry, rz) applies X, then Y, then Z (m = Rz Ry Rx), degrees."""
    ry = -math.asin(max(-1, min(1, m[2, 0])))
    if abs(m[2, 0]) < .999999:
        rx, rz = math.atan2(m[2, 1], m[2, 2]), math.atan2(m[1, 0], m[0, 0])
    else:
        rx, rz = math.atan2(-m[1, 2], m[1, 1]), 0.0
    return [math.degrees(a) for a in (rx, ry, rz)]


def plan(cam, w, h):
    """The Bob render (canvas size, vertical fov, rotation in camera space) and the homography
    from the frame's pixels to the render's."""
    fp = (h/2)/math.tan(math.radians(cam['fov_vertical_deg'])/2)
    # Blender's shift with sensor fit HORIZONTAL is in units of the frame's width.
    cx, cy = w/2-cam['shift'][0]*w, h/2+cam['shift'][1]*w
    corners = np.array([[0, 0], [w, 0], [w, h], [0, h]], float)

    def rays(px):
        return np.c_[(px[:, 0]-cx)/fp, np.ones(len(px)), -(px[:, 1]-cy)/fp]

    def fit(turn):
        d = rays(corners) @ turn.T
        x, y = fp*d[:, 0]/d[:, 1], -fp*d[:, 2]/d[:, 1]
        hw, hh = math.ceil(np.abs(x).max())+2, math.ceil(np.abs(y).max())+2
        return 2*hw, 2*hh, np.c_[hw+x, hh+y]

    turn = np.eye(3)
    cw, ch, quad = fit(turn)
    mode = 'canvas'
    if cw*ch > CANVAS_LIMIT*w*h:
        f = rays(np.array([[w/2, h/2]]))[0]
        f /= np.linalg.norm(f)
        r = np.cross(f, [0, 0, 1])
        r /= np.linalg.norm(r)
        turn = np.array([r, f, np.cross(r, f)])
        cw, ch, quad = fit(turn)
        mode = 'turned'
    fov = math.degrees(2*math.atan((ch/2)/fp))
    return {'size': (cw, ch), 'fov': fov, 'turn': turn, 'quad': quad, 'mode': mode}


def homography(src, dst):
    """Coefficients for PIL's PERSPECTIVE transform: output (frame) pixel -> input (render) pixel."""
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u*x, -u*y, u])
        a.append([0, 0, 0, x, y, 1, -v*x, -v*y, v])
    a = np.array(a, float)
    return np.linalg.solve(a[:, :8], a[:, 8])


# ---------------------------------------------------------------- scene


def scene(parts, cam, p, spp):
    pos, rows = basis(cam)
    m = p['turn'] @ rows
    rx, ry, rz = euler_xyz(m)
    lines = [f'# spot_bob v{VERSION}: camera at the origin looking along +Y, its up on +Z']
    for i, (obj, params) in enumerate(parts):
        lines.append(f'p{i:03d} = load("{obj}") | move({-pos[0]:.6f},{-pos[1]:.6f},{-pos[2]:.6f}) '
                     f'| rot({rx:.6f},{ry:.6f},{rz:.6f}) | {mat_call(params)}')
    # spot_render_blender.py: world (.62, .63, .64) linear at strength 1 and a 2.5 sun along
    # camera (.45, -.6, -1): right, down, forward. In this frame x is right, y forward, z up.
    sun = p['turn'] @ np.array([.45, 1, -.6])
    world = srgb([.62, .63, .64])
    lines += [f'light("sun", dir=({sun[0]:.4f},{sun[1]:.4f},{sun[2]:.4f}), power=2.5, angle=8)',
              'world(color=({:.4f},{:.4f},{:.4f}), strength=1)'.format(*world),
              f'camera((0,0,0), (0,1,0), fov={p["fov"]:.6f})',
              f'render(size=({p["size"][0]},{p["size"][1]}), spp={spp}, ground=false, transparent=true, '
              'tonemap="agx", exposure=0, round=0)']
    return '\n'.join(lines)+'\n'


# ---------------------------------------------------------------- alignment


def edges(rgb):
    g = ndimage.gaussian_filter(np.asarray(rgb.convert('L'), float), 1.2)
    mag = np.hypot(ndimage.sobel(g, 0), ndimage.sobel(g, 1))
    return mag > max(np.percentile(mag, 90), .12*mag.max())


def alignment(bob, model):
    """The shift (dx, dy) that best lays Bob's edges onto the Blender render's (subpixel; 0, 0 when
    the two line up), and at no shift the mean distance (px, capped at 10) from Bob's edge pixels
    to the nearest Blender edge and the share of them within 2 px. Shading edges differ between
    the renderers; the silhouette and part outlines carry the alignment."""
    eb, em = edges(bob), edges(model)
    dist = np.minimum(ndimage.distance_transform_edt(~em), 10)
    ys, xs = np.nonzero(eb)
    h, w = em.shape
    r = 6
    score = np.full((2*r+1, 2*r+1), np.inf)
    for dy in range(-r, r+1):
        for dx in range(-r, r+1):
            x, y = xs+dx, ys+dy
            ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
            score[dy+r, dx+r] = dist[y[ok], x[ok]].mean() if ok.any() else np.inf
    j, i = np.unravel_index(np.argmin(score), score.shape)

    def sub(a, b, c):
        d = a-2*b+c
        return 0 if d <= 0 else .5*(a-c)/d
    dx = i-r+(sub(score[j, i-1], score[j, i], score[j, i+1]) if 0 < i < 2*r else 0)
    dy = j-r+(sub(score[j-1, i], score[j, i], score[j+1, i]) if 0 < j < 2*r else 0)
    d0 = dist[ys, xs]
    return {'dx': round(float(dx), 2), 'dy': round(float(dy), 2), 'mean_px': round(float(d0.mean()), 2),
            'within_2px': round(float((d0 <= 2).mean()), 3)}, eb, em


def check_sheet(path, model, eb, em):
    base = (np.asarray(model.convert('L'), float)*.45).astype(np.uint8)
    out = np.stack([base]*3, -1)
    out[em] = (0, 220, 255)
    out[eb] = (255, 40, 40)
    out[eb & em] = (255, 255, 255)
    Image.fromarray(out).save(path, quality=88)


# ---------------------------------------------------------------- manifest


def sha(path, n=None):
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    return h[:n] if n else h


def bob_fields(model, c):
    """The manifest fields for a current Bob render of this view (same GLB and camera), or {}."""
    folder = DATA/model['id']
    side, jpg, cam = (folder/f"{c['id']}-bob.json", folder/f"{c['id']}-bob.jpg", folder/f"{c['id']}-camera.json")
    if not (side.is_file() and jpg.is_file() and cam.is_file()):
        return {}
    s = json.loads(side.read_text())
    if s.get('glb_sha256') != model['glb_sha256'] or s.get('camera_sha256') != sha(cam, 12) \
            or s.get('size') != [c['width'], c['height']] or not s.get('aligned', True):
        return {}
    return {'bob': f"data/{model['id']}/{c['id']}-bob.jpg", 'bob_ms': s['ms']}


@contextmanager
def manifest_lock():
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def patch_manifest():
    with manifest_lock():
        path = DATA/'manifest.json'
        manifest = json.loads(path.read_text())
        n = 0
        for m in manifest['models']:
            for c in m['comparisons']:
                c.pop('bob', None)
                c.pop('bob_ms', None)
                fields = bob_fields(m, c)
                c.update(fields)
                n += bool(fields)
        path.write_text(json.dumps(manifest, indent=2)+'\n')
        (ROOT/'spot/web/rebuild.stamp').write_text(manifest['generated_utc']+' bob\n')
    log(f'Manifest: {n} views with a Bob render')


# ---------------------------------------------------------------- main


def render_view(bob, model, c, glb_sha, glb, spp, force, cpu):
    folder, work = DATA/model['id'], WORK/model['id']
    cam_path = folder/f"{c['id']}-camera.json"
    cam = json.loads(cam_path.read_text())
    w, h, hide = c['width'], c['height'], sorted(c['view'].get('hide', []))
    key = hashlib.sha256(json.dumps([VERSION, glb_sha, {k: cam[k] for k in ('position', 'target', 'up', 'fov_vertical_deg', 'shift')},
                                     hide, w, h, spp, cpu]).encode()).hexdigest()[:16]
    side, jpg = folder/f"{c['id']}-bob.json", folder/f"{c['id']}-bob.jpg"
    if not force and side.is_file() and jpg.is_file() and json.loads(side.read_text()).get('key') == key:
        s = json.loads(side.read_text())
        log(f"  {model['id']}/{c['id']}: cached ({s['ms']} ms, offset {s['alignment']['dx']:+.2f},{s['alignment']['dy']:+.2f} px)")
        return s
    parts_dir = work/f"parts-{glb_sha[:12]}-{hashlib.sha256(json.dumps(hide).encode()).hexdigest()[:8]}-v{VERSION}"
    t0 = time.time()
    parts = export_parts(glb, hide, parts_dir)
    export_s = time.time()-t0
    p = plan(cam, w, h)
    pipe = work/f"{c['id']}.pipe"
    pipe.write_text(scene(parts, cam, p, spp))
    raw = work/f"{c['id']}-raw.png"
    t0 = time.time()
    run = subprocess.run([bob, 'eval', '--json', *(['--cpu'] if cpu else []), '--render', str(raw), str(pipe)],
                         capture_output=True, text=True, timeout=900)
    ms = round((time.time()-t0)*1000)
    info = {}
    try:
        info = json.loads(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        pass
    if run.returncode or not raw.is_file() or not info.get('ok', False):
        raise RuntimeError((info.get('error') or run.stderr or run.stdout)[-800:])
    rgba = Image.open(raw).convert('RGBA')
    frame = np.array([[0, 0], [w, 0], [w, h], [0, h]], float)
    coeffs = homography(frame, p['quad'])
    out = rgba.transform((w, h), Image.Transform.PERSPECTIVE, tuple(coeffs), resample=Image.Resampling.BICUBIC)
    flat = Image.new('RGB', (w, h), BACKGROUND)
    flat.paste(out, mask=out.split()[3])
    flat.save(jpg, quality=90)
    model_jpg = folder/f"{c['id']}-model.jpg"
    align, eb, em = alignment(flat, Image.open(model_jpg).convert('RGB'))
    check_sheet(work/f"{c['id']}-check.jpg", Image.open(model_jpg), eb, em)
    s = {'key': key, 'version': VERSION, 'glb_sha256': glb_sha[:12], 'camera_sha256': sha(cam_path, 12), 'size': [w, h],
         'ms': ms, 'export_s': round(export_s, 2), 'spp': spp, 'device': 'cpu' if cpu else 'metal', 'canvas': list(p['size']),
         'mode': p['mode'], 'parts': len(parts), 'render': info.get('render', ''), 'alignment': align,
         'aligned': math.hypot(align['dx'], align['dy']) <= ALIGNED_SHIFT_PX and align['within_2px'] >= ALIGNED_SHARE}
    side.write_text(json.dumps(s, indent=1)+'\n')
    log(f"  {model['id']}/{c['id']}: {ms} ms bob ({p['mode']} {p['size'][0]}x{p['size'][1]}, {len(parts)} parts, spp {spp}), "
        f"export {export_s:.1f} s, offset {align['dx']:+.2f},{align['dy']:+.2f} px, edges within 2 px {align['within_2px']:.0%} (mean {align['mean_px']} px)")
    if not s['aligned']:
        log(f"  {model['id']}/{c['id']}: NOT LISTED, Bob's edges do not match {model_jpg.name} "
            f"(see {(work/(c['id']+'-check.jpg')).relative_to(ROOT)}); is the GLB in data/ the one rendered?")
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('only', nargs='*')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--spp', type=int, default=64)
    ap.add_argument('--cpu', action='store_true', help="Bob's CPU backend instead of Metal")
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--manifest', type=Path, default=DATA/'manifest.json', help='read the models and views from here')
    ap.add_argument('--no-manifest', action='store_true', help='write the images only; do not update manifest.json')
    a = ap.parse_args()
    bob = bob_binary()
    if not bob:
        raise SystemExit('spot_bob: no bob binary (BOB=, PATH or ~/.local/bin/bob)')
    manifest = json.loads(a.manifest.read_text())
    failed = []
    for model in manifest['models']:
        views = [c for c in model['comparisons']
                 if a.all or not a.only or model['id'] in a.only or f"{model['id']}/{c['id']}" in a.only]
        if not views:
            continue
        glb = DATA/model['id']/Path(model['glb']).name
        if not glb.is_file():
            log(f"  skip {model['id']}: no {glb.relative_to(ROOT)}")
            continue
        glb_sha = sha(glb)
        (WORK/model['id']).mkdir(parents=True, exist_ok=True)
        for c in views:
            try:
                render_view(bob, model, c, glb_sha, glb, a.spp, a.force, a.cpu)
            except Exception as e:  # one model's trouble must not block the others
                failed.append(f"{model['id']}/{c['id']}")
                log(f"  skip {model['id']}/{c['id']}: {type(e).__name__}: {e}")
    if not a.no_manifest:
        patch_manifest()
    if failed:
        log(f'Bob: skipped {failed}')


if __name__ == '__main__':
    main()
