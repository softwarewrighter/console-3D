# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "opencv-python-headless", "scikit-image", "pillow"]
# ///
"""Edge-walk audit: walk every photo's edges against the model rendered from the
same camera, and write the disagreements as a backlog an agent can act on.

  uv run scripts/edge_audit/audit.py <model> [view ...] [--glb PATH] [--radius PX] [--no-cache]

For each comparison view of <model> in spot/comparisons.json:
 1. render_ids.py (Blender, through scripts/gpu_slot.py) renders part ids,
    depth, normals and a shaded image with the comparison's exact camera, at
    the size of spot/web/data/<model>/<view>-photo.jpg;
 2. the global misalignment between photo edges and model edges is measured
    (oriented chamfer, small similarity transform); over --align-max px it is
    compensated and the camera is flagged for a re-solve;
 3. model edges (id, depth, crease and material boundaries) and photo edges
    (Canny) are linked into contours, split at corners and sampled every few
    px; each sample searches along its normal within +-radius for an edge of
    compatible orientation in the other image, with a sliding consensus along
    the contour so clutter does not win;
 4. bad samples are clustered into segments, attributed to parts through the
    id map, converted to mm with depth and focal length, classified (offset,
    missing, extra, corner, angle), scored and merged across views.

Writes work/audit/<model>/<YYYYMMDD-HHMM>/: backlog.json, report.md,
report.html, items/<id>.jpg (photo | model | overlay), views/<view>-*.jpg.
Per-model settings: scripts/edge_audit/config/<model>.json. Accepted or known
items: scripts/edge_audit/config/<model>.suppress.json and/or
work/audit/<model>/suppress.json (see docs/refinement.md).
"""
import argparse
import fnmatch
import hashlib
import json
import math
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage, optimize
from skimage.morphology import skeletonize

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATA = ROOT/'spot/web/data'
TYPES = {1: 'silhouette', 2: 'occluding', 3: 'crease', 4: 'material'}
TYPE_CONF = {1: 1.0, 2: .9, 3: .6, 4: .75}
AXES = {'+X': (1, 0, 0), '-X': (-1, 0, 0), '+Y': (0, 1, 0), '-Y': (0, -1, 0), '+Z': (0, 0, 1), '-Z': (0, 0, -1)}
AXIS_WORDS = {'+X': 'right (+X)', '-X': 'left (-X)', '+Y': 'back (+Y)', '-Y': 'forward (-Y)', '+Z': 'up (+Z)', '-Z': 'down (-Z)'}


# ----------------------------------------------------------------- camera
class Camera:
    """Pinhole camera of spot_render_blender.py's `exact` branch, plus an optional
    2D similarity applied after projection (alignment compensation)."""

    def __init__(self, e, W, H):
        self.e, self.W, self.H = e, W, H
        self.pos = np.asarray(e['position'], float)
        f = np.asarray(e['target'], float)-self.pos
        self.f = f/np.linalg.norm(f)
        r = np.cross(self.f, e['up'])
        self.r = r/np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.fp = (H/2)/math.tan(math.radians(e['fov_vertical_deg'])/2)
        L = max(W, H)
        self.c = np.array([W/2-e['shift'][0]*L, H/2+e['shift'][1]*L])
        self.M = np.eye(3)  # 2D post-transform (homogeneous)

    def project(self, P):
        d = np.atleast_2d(P)-self.pos
        x, y, z = d@self.r, d@self.u, d@self.f
        uv = np.stack([self.c[0]+self.fp*x/z, self.c[1]-self.fp*y/z, np.ones_like(z)], -1)@self.M.T
        return uv[:, :2]

    def backproject(self, uv, z):
        uv = np.atleast_2d(uv)
        q = np.c_[uv, np.ones(len(uv))]@np.linalg.inv(self.M).T
        z = np.atleast_1d(z)[:, None]
        return self.pos+z*(((q[:, :1]-self.c[0])/self.fp)*self.r-((q[:, 1:2]-self.c[1])/self.fp)*self.u+self.f)

    def mm_per_px(self, z):
        return 1000*z/self.fp/math.sqrt(abs(np.linalg.det(self.M[:2, :2])))


# ----------------------------------------------------------------- config
def load_config(model_id):
    p = HERE/'config'/f'{model_id}.json'
    return json.loads(p.read_text()) if p.is_file() else {}


def matches(part, patterns):
    names = (part.get('part', ''), part.get('mesh', ''), part.get('group', ''))
    return any(fnmatch.fnmatchcase(n, pat) for pat in patterns for n in names)


def load_suppress(model_id):
    out = []
    for p in (HERE/'config'/f'{model_id}.suppress.json', ROOT/'work/audit'/model_id/'suppress.json'):
        if p.is_file():
            out += json.loads(p.read_text()).get('suppress', [])
    return out


def _segments(item, view):
    """An item's segments in one view: live clusters, or a saved backlog's segments_detail."""
    pv = item.get('per_view', {}).get(view, {})
    return pv.get('clusters') or pv.get('segments_detail') or []


def suppressed(item, rules):
    """The reason of the first rule that covers the item, or None. A rule with
    `near` ([view, x, y, radius px]) is matched by geometry: the item's class
    (the rule's `class`, else the class in its `key`) and its main image centre,
    or half of its edge length, within the radius in that view; its `key` is then
    not required, so a part renamed, split or welded by a later build stays
    suppressed (a `part` glob, when given, must still match one of the item's
    part names). Without `near`, `key` must match."""
    for r in rules:
        rcls = r.get('class') or (r['key'].split('|')[0] if r.get('key') else None)
        if rcls and rcls != item['class']:
            continue
        if 'view' in r and r['view'] not in item['views']:
            continue
        if 'near' in r:  # most of the item is there: its main centre, or half its edge length
            v, x, y, rad = r['near']
            main = item.get('per_view', {}).get(v, {}).get('centroid_px')
            segs = _segments(item, v)
            inside = sum(max(k.get('length_mm') or 0, 1) for k in segs if k.get('centroid_px') and math.hypot(k['centroid_px'][0]-x, k['centroid_px'][1]-y) <= rad)
            total = sum(max(k.get('length_mm') or 0, 1) for k in segs)
            if not ((main and math.hypot(main[0]-x, main[1]-y) <= rad) or (total and inside >= .5*total)):
                continue
        elif 'key' in r and r['key'] != item['key']:
            continue
        if 'part' in r and not any(fnmatch.fnmatchcase(n, r['part']) for n in [item['part']]+sorted(part_names(item['part']))):
            continue
        return r.get('reason', 'suppressed')
    return None


# ----------------------------------------------------------------- render
def sha12(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def render_view(glb, view, size, camera, hide, cache, device, fresh=False):
    key = hashlib.sha256(json.dumps([sha12(glb), camera, hide, size, 3]).encode()).hexdigest()[:12]
    folder = cache/key
    if not fresh and all((folder/f'{view}-{k}').is_file() for k in ('ids.npy', 'depth.npy', 'normal.npy', 'ids.json', 'shaded.png')):
        return folder, True
    folder.mkdir(parents=True, exist_ok=True)
    job = folder/'job.json'
    job.write_text(json.dumps({'width': size[0], 'height': size[1], 'camera': camera, 'hide': hide,
                               'device': device, 'shaded_samples': 24}))
    cmd = ['uv', 'run', '--no-project', 'python', '-I', str(ROOT/'scripts/gpu_slot.py'),
           'blender', '--background', '--factory-startup', '-noaudio', '--python-exit-code', '1',
           '--python', str(HERE/'render_ids.py'), '--', str(glb), str(folder), view, str(job)]
    run = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if run.returncode or not (folder/f'{view}-ids.npy').is_file():
        raise SystemExit(f'{view}: render_ids failed\n{run.stdout[-3000:]}\n{run.stderr[-2000:]}')
    return folder, False


# ----------------------------------------------------------------- edges
def angdiff(a, b):
    """Difference of undirected orientations (radians, mod pi), in [0, pi/2]."""
    d = np.abs((a-b) % np.pi)
    return np.minimum(d, np.pi-d)


def model_edges(ids, depth, normal, mesh_of):
    """Edge pixels of the model from exact maps: 1 silhouette, 2 depth jump
    (occluding), 3 crease (>22 deg), 4 material boundary. Each edge lands on
    the nearer pixel. Returns (type map, owner id map, other id map)."""
    H, W = ids.shape
    etype = np.zeros((H, W), np.uint8)
    other = np.zeros((H, W), np.int32)
    fg = ids > 0
    nrm = normal.astype(np.float32)
    for dy, dx in ((0, 1), (1, 0)):
        a = (slice(0, H-dy), slice(0, W-dx))
        b = (slice(dy, H), slice(dx, W))
        ia, ib = ids[a], ids[b]
        fa, fb = fg[a], fg[b]
        za, zb = depth[a], depth[b]
        sil = fa != fb
        both = fa & fb
        with np.errstate(invalid='ignore'):
            jump = both & (np.abs(za-zb) > .006*np.minimum(za, zb)+.004)
        cos = np.einsum('ijk,ijk->ij', nrm[a], nrm[b])
        crease = both & ~jump & (cos < math.cos(math.radians(22)))
        mat = both & ~jump & ~crease & (ia != ib) & (mesh_of[ia] != mesh_of[ib])
        t = np.zeros(ia.shape, np.uint8)
        t[mat] = 4
        t[crease] = 3
        t[jump] = 2
        t[sil] = 1
        a_near = np.where(sil, fa, np.where(both, za <= zb, True))
        for near, side, oth in ((a_near, a, ib), (~a_near, b, ia)):
            m = (t > 0) & near
            cur = etype[side]
            upd = m & ((cur == 0) | (t < cur))
            cur[upd] = t[upd]
            other[side][upd] = np.where(sil, 0, oth)[upd]
    return etype, ids.copy(), other


def structure_orientation(mask, s1=1.0, s2=2.0):
    """Line orientation (radians, mod pi) of a thin-edge map from its structure tensor."""
    g = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), s1)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    jxx = cv2.GaussianBlur(gx*gx, (0, 0), s2)
    jxy = cv2.GaussianBlur(gx*gy, (0, 0), s2)
    jyy = cv2.GaussianBlur(gy*gy, (0, 0), s2)
    return (0.5*np.arctan2(2*jxy, jxx-jyy)+np.pi/2) % np.pi


def photo_edges(img, lo, hi, sigma):
    """Canny on luminance and on the two Lab chroma channels; line orientation from Sobel."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    out = np.zeros(img.shape[:2], bool)
    gray = cv2.GaussianBlur(lab[..., 0], (0, 0), sigma)
    out |= cv2.Canny(gray, lo, hi, L2gradient=True) > 0
    for ch in (1, 2):
        c = cv2.GaussianBlur(lab[..., ch], (0, 0), sigma)
        out |= cv2.Canny(c, lo*.8, hi*.8, L2gradient=True) > 0
    gx = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(gray.astype(np.float32), cv2.CV_32F, 0, 1)
    ori = (np.arctan2(gy, gx)+np.pi/2) % np.pi
    tens = structure_orientation(out)
    weak = np.hypot(gx, gy) < 8  # chroma-only edges: no luminance gradient direction
    ori[weak] = tens[weak]
    return out, ori


# ----------------------------------------------------------------- contours
def trace(mask, min_len=10, corner_deg=38, k=5):
    """Link a thin edge map into ordered chains, split at junctions and at
    curvature corners. Returns (list of (N,2) xy arrays, corners (M,2) xy)."""
    sk = skeletonize(mask)
    nb = ndimage.convolve(sk.astype(np.uint8), np.ones((3, 3), np.uint8), mode='constant')-1
    junction = sk & (nb >= 3)
    jd = ndimage.binary_dilation(junction, np.ones((3, 3), bool)) & sk
    rest = sk & ~jd
    lab, n = ndimage.label(rest, structure=np.ones((3, 3)))
    jl, nj = ndimage.label(junction, np.ones((3, 3)))
    corners = [np.array(c)[::-1] for c in ndimage.center_of_mass(junction, jl, range(1, nj+1))] if nj else []
    chains = []
    offsets = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if sl is None:
            continue
        ys, xs = np.nonzero(lab[sl] == i+1)
        if len(ys) < min_len:
            continue
        pts = set(zip((ys+sl[0].start).tolist(), (xs+sl[1].start).tolist()))
        deg = {p: sum((p[0]+dy, p[1]+dx) in pts for dy, dx in offsets) for p in pts}
        while pts:
            start = min((p for p in pts if deg[p] <= 1), default=next(iter(pts)), key=lambda p: (p[0], p[1]))
            path = [start]
            pts.discard(start)
            cur = start
            while True:
                nxt = None
                for dy, dx in offsets:
                    q = (cur[0]+dy, cur[1]+dx)
                    if q in pts:
                        nxt = q
                        break
                if nxt is None:
                    break
                path.append(nxt)
                pts.discard(nxt)
                cur = nxt
            if len(path) >= min_len:
                chains.append(np.array(path)[:, ::-1].astype(float))
    # split at curvature corners
    out = []
    cos_lim = math.cos(math.radians(corner_deg))
    for c in chains:
        if len(c) < 2*k+2:
            out.append(c)
            continue
        v1 = c[k:-k]-c[:-2*k]
        v2 = c[2*k:]-c[k:-k]
        cs = np.einsum('ij,ij->i', v1, v2)/(np.linalg.norm(v1, axis=1)*np.linalg.norm(v2, axis=1)+1e-9)
        cut = []
        i = 0
        while i < len(cs):
            if cs[i] < cos_lim:
                j = i
                while j+1 < len(cs) and cs[j+1] < cos_lim:
                    j += 1
                m = i+int(np.argmin(cs[i:j+1]))
                cut.append(m+k)
                i = j+1
            else:
                i += 1
        prev = 0
        for m in cut:
            corners.append(c[m])
            if m-prev >= min_len//2:
                out.append(c[prev:m])
            prev = m+1
        if len(c)-prev >= min_len//2:
            out.append(c[prev:])
    return out, np.array(corners).reshape(-1, 2)


def sample(chains, corners, step):
    """Samples every `step` px along each chain: xy, unit normal, orientation,
    chain index, arc position, corner weight."""
    xy, nrm, ori, cid, arc, w = [], [], [], [], [], []
    tree = None
    if len(corners):
        from scipy.spatial import cKDTree
        tree = cKDTree(corners)
    for ci, c in enumerate(chains):
        n = len(c)
        for i in range(min(step//2, n-1), n, step):
            seg = c[max(0, i-4):i+5]
            d = seg-seg.mean(0)
            _, _, vt = np.linalg.svd(d, full_matrices=False)
            t = vt[0]
            xy.append(c[i])
            nrm.append((-t[1], t[0]))
            ori.append(math.atan2(t[1], t[0]) % math.pi)
            cid.append(ci)
            arc.append(i)
    xy = np.array(xy).reshape(-1, 2)
    if tree is not None and len(xy):
        d, _ = tree.query(xy)
        w = np.where(d < 8, 2.0, 1.0)
    else:
        w = np.ones(len(xy))
    return {'xy': xy, 'n': np.array(nrm).reshape(-1, 2), 'ori': np.array(ori), 'chain': np.array(cid, int),
            'arc': np.array(arc, int), 'w': w}


def search(s, target, tori, R, max_ang):
    """Per sample, the signed offsets t (px along its normal) of compatible edges
    in `target` within +-R: a list of arrays."""
    H, W = target.shape
    dt, (iy, ix) = ndimage.distance_transform_edt(~target, return_indices=True)
    ts = np.arange(-R, R+1, 1.0)
    q = s['xy'][:, None, :]+ts[None, :, None]*s['n'][:, None, :]
    qx = np.clip(np.rint(q[..., 0]).astype(int), 0, W-1)
    qy = np.clip(np.rint(q[..., 1]).astype(int), 0, H-1)
    inside = (q[..., 0] >= 0) & (q[..., 0] < W) & (q[..., 1] >= 0) & (q[..., 1] < H)
    d = dt[qy, qx]
    o = tori[iy[qy, qx], ix[qy, qx]]
    ok = inside & (d <= 1.0) & (angdiff(o, s['ori'][:, None]) <= max_ang)
    cands = []
    for row, drow in zip(ok, d):
        if not row.any():
            cands.append(np.zeros(0))
            continue
        idx = np.flatnonzero(row)
        groups = np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1)
        cands.append(np.array([ts[g[np.argmin(drow[g])]] for g in groups]))
    return cands


def consensus(s, cands, tol, win=4, bin_px=2.0):
    """Choose one offset per sample: a compatible edge within tol counts as a
    match; otherwise the candidate nearest the local mode (over +-win samples
    of the same chain), if that mode has support. NaN: no match."""
    n = len(cands)
    out = np.full(n, np.nan)
    order = np.lexsort((s['arc'], s['chain']))
    chain = s['chain'][order]
    for i_pos, i in enumerate(order):
        c = cands[i]
        if len(c) and np.min(np.abs(c)) <= tol:
            out[i] = c[np.argmin(np.abs(c))]
            continue
        lo, hi = i_pos, i_pos
        while lo-1 >= 0 and chain[lo-1] == chain[i_pos] and i_pos-(lo-1) <= win:
            lo -= 1
        while hi+1 < n and chain[hi+1] == chain[i_pos] and (hi+1)-i_pos <= win:
            hi += 1
        pool = [cands[j] for j in order[lo:hi+1] if len(cands[j])]
        if not len(c) or len(pool) < 3:
            continue
        allc = np.concatenate(pool)
        # mode: the value with most candidates within bin_px, closer to 0 on ties
        support = np.array([(np.abs(allc-v) <= bin_px).sum() for v in allc])-np.abs(allc)*1e-3
        mode = allc[np.argmax(support)]
        if (np.abs(allc-mode) <= bin_px).sum() < 3:
            continue
        j = np.argmin(np.abs(c-mode))
        if abs(c[j]-mode) <= bin_px+1:
            out[i] = c[j]
    return out


# ----------------------------------------------------------------- alignment
def align(model_mask, model_ori, photo_mask, photo_ori, R=40, bins=8, tau=10.0):
    """Similarity (tx, ty, rot, scale) about the model edges' centroid that
    minimises a truncated oriented chamfer from model edges to photo edges."""
    H, W = photo_mask.shape
    width = np.pi/bins
    dts = []
    for b in range(bins):
        centre = (b+.5)*width
        sel = photo_mask & (angdiff(photo_ori, centre) <= 1.5*width)
        dts.append(cv2.distanceTransform((~sel).astype(np.uint8), cv2.DIST_L2, 5) if sel.any() else np.full((H, W), 1e3, np.float32))
    dts = np.stack(dts)
    ys, xs = np.nonzero(model_mask)
    keep = np.arange(len(xs))[::max(1, len(xs)//20000)]
    P = np.c_[xs[keep], ys[keep]].astype(float)
    th = model_ori[ys[keep], xs[keep]]
    c0 = P.mean(0)

    def transform(p):
        tx, ty, r, ls = p
        s = math.exp(ls)
        cr, sr = math.cos(r)*s, math.sin(r)*s
        A = np.array([[cr, -sr], [sr, cr]])
        return A, c0+np.array([tx, ty])-A@c0

    def cost(p, pts=P, ths=th):
        A, t = transform(p)
        q = pts@A.T+t
        b = (((ths+p[2]) % np.pi)/width).astype(int) % bins
        qx = np.clip(q[:, 0], 0, W-1)
        qy = np.clip(q[:, 1], 0, H-1)
        d = dts[b, qy.astype(int), qx.astype(int)]
        return float(np.mean(np.minimum(d, tau)))

    base = cost((0, 0, 0, 0))
    best = (base, (0, 0, 0, 0))
    sub = slice(None, None, 4)
    for tx in range(-R, R+1, 3):
        for ty in range(-R, R+1, 3):
            v = cost((tx, ty, 0, 0), P[sub], th[sub])
            if v < best[0]:
                best = (v, (tx, ty, 0, 0))
    res = optimize.minimize(cost, np.array(best[1], float), method='Powell',
                            options={'xtol': .05, 'ftol': 1e-4, 'maxfev': 3000})
    p = res.x if res.fun <= cost(best[1]) else np.array(best[1], float)
    A, t = transform(p)
    moved = P@A.T+t-P
    return {'tx': float(p[0]), 'ty': float(p[1]), 'rot_deg': math.degrees(p[2]), 'scale': math.exp(p[3]),
            'rms_px': float(np.sqrt(np.mean(np.sum(moved**2, 1)))), 'max_px': float(np.max(np.hypot(*moved.T))),
            'chamfer_before': base, 'chamfer_after': cost(p), 'M': np.vstack([np.c_[A, t], [0, 0, 1]])}


def oriented_dts(photo_mask, photo_ori, bins=8):
    H, W = photo_mask.shape
    width = np.pi/bins
    dts = []
    for b in range(bins):
        sel = photo_mask & (angdiff(photo_ori, (b+.5)*width) <= 1.5*width)
        dts.append(cv2.distanceTransform((~sel).astype(np.uint8), cv2.DIST_L2, 5) if sel.any() else np.full((H, W), 1e3, np.float32))
    return np.stack(dts), width


def refine_camera(cam, model_mask, model_ori, depth, photo_mask, photo_ori, bins=8):
    """Pose (rotation, position) and focal that minimise a truncated oriented
    chamfer from the model's edge pixels, back-projected with their depth, to
    the photo's edges. Returns (exact camera dict, before px, after px, rms move px)."""
    H, W = photo_mask.shape
    dts, width = oriented_dts(photo_mask, photo_ori, bins)
    ys, xs = np.nonzero(model_mask & np.isfinite(depth))
    keep = np.arange(len(xs))[::max(1, len(xs)//12000)]
    xs, ys = xs[keep], ys[keep]
    X = cam.backproject(np.c_[xs, ys].astype(float), depth[ys, xs])
    tang = np.c_[np.cos(model_ori[ys, xs]), np.sin(model_ori[ys, xs])]
    X2 = cam.backproject(np.c_[xs, ys]+3*tang, depth[ys, xs])  # a point along the edge, for its projected orientation
    e = cam.e
    centre = X.mean(0)

    def make(p):
        from scipy.spatial.transform import Rotation as Rot
        rot = Rot.from_rotvec(np.asarray(p[:3])*1e-3)  # mrad, about the model's edge centroid
        pos = centre+rot.apply(cam.pos-centre)+np.asarray(p[3:6])*1e-2  # cm
        fwd = rot.apply(cam.f)
        up = rot.apply(cam.u)
        fov = 2*math.degrees(math.atan(math.tan(math.radians(e['fov_vertical_deg'])/2)*math.exp(-p[6]*1e-2)))
        return {'position': pos.tolist(), 'target': (pos+fwd*np.linalg.norm(np.asarray(e['target'])-cam.pos)).tolist(),
                'up': up.tolist(), 'fov_vertical_deg': fov, 'shift': list(e['shift'])}

    def cost(p, tau):
        c = Camera(make(p), W, H)
        q, q2 = c.project(X), c.project(X2)
        ori = np.arctan2(q2[:, 1]-q[:, 1], q2[:, 0]-q[:, 0]) % np.pi
        b = (ori/width).astype(int) % bins
        qx = np.clip(q[:, 0], 0, W-1).astype(int)
        qy = np.clip(q[:, 1], 0, H-1).astype(int)
        return float(np.mean(np.minimum(dts[b, qy, qx], tau)))

    p = np.zeros(7)
    before = cost(p, 10)
    for tau in (20, 10, 6):
        res = optimize.minimize(cost, p, args=(tau,), method='Powell', options={'xtol': .02, 'ftol': 1e-5, 'maxfev': 4000})
        p = res.x
    new = make(p)
    moved = Camera(new, W, H).project(X)-cam.project(X)
    return new, before, cost(p, 10), float(np.sqrt(np.mean(np.sum(moved**2, 1)))), p


# ----------------------------------------------------------------- per view
def analyse_view(model, c, cfg, args, glb, cache, stamp_dir):
    view = c['id']
    t0 = time.time()
    photo = cv2.imread(str(ROOT/c['photo_path']) if 'photo_path' in c else str(DATA/model['id']/f'{view}-photo.jpg'))
    H, W = photo.shape[:2]
    camera = c['camera'] if 'exact' in c.get('camera', {}) else {'exact': json.loads((DATA/model['id']/f'{view}-camera.json').read_text())}
    if args.cameras:  # {view: exact camera}, e.g. the comparison cameras an older GLB was built against
        cams = json.loads(Path(args.cameras).read_text())
        if view in cams:
            camera = {'exact': cams[view].get('exact', cams[view])}
            c = {**c, 'camera': camera}
    vcfg = cfg.get('views', {}).get(view, {})
    ignore_pat = cfg.get('ignore_parts', [])+vcfg.get('ignore_parts', [])
    ignore_groups = vcfg.get('ignore_groups', [])+cfg.get('ignore_groups', [])
    texture_pat = cfg.get('texture_parts', [])+vcfg.get('texture_parts', [])
    occl = np.zeros((H, W), bool)  # occluders: fractions [l, t, r, b] of the photo
    for l, t, r, b in vcfg.get('occluders', []):
        occl[round(t*H):round(b*H), round(l*W):round(r*W)] = True
    pe_strong, pori = photo_edges(photo, args.canny_lo, args.canny_hi, args.sigma)
    pe_weak, _ = photo_edges(photo, args.canny_lo*.5, args.canny_hi*.5, args.sigma)
    t_render = 0
    renders_cached = []

    def load(camera):
        nonlocal t_render
        t = time.time()
        folder, cached = render_view(glb, view, (W, H), camera, c.get('hide', []), cache, args.device, args.no_cache)
        t_render += time.time()-t
        renders_cached.append(cached)
        m = {'ids': np.load(folder/f'{view}-ids.npy'), 'depth': np.load(folder/f'{view}-depth.npy'),
             'normal': np.load(folder/f'{view}-normal.npy').astype(np.float32),
             'meta': json.loads((folder/f'{view}-ids.json').read_text()), 'folder': folder}
        sh = cv2.imread(str(folder/f'{view}-shaded.png'), cv2.IMREAD_UNCHANGED)
        if sh.shape[2] == 4:
            a = sh[..., 3:4].astype(np.float32)/255
            sh = (sh[..., :3]*a+np.array([208, 205, 201])*(1-a)).astype(np.uint8)
        m['shaded'] = sh
        return m

    m = load(camera)
    parts = {int(k): v for k, v in m['meta']['parts'].items()}
    n_ids = max(parts)+1
    mesh_names = sorted({p['mesh'] for p in parts.values()})
    mesh_of = np.zeros(n_ids, np.int32)
    for k, p in parts.items():
        mesh_of[k] = mesh_names.index(p['mesh'])+1
    ignored = np.zeros(n_ids, bool)
    texture = np.zeros(n_ids, bool)
    for k, p in parts.items():
        ignored[k] = matches(p, ignore_pat) or p['group'] in ignore_groups
        texture[k] = matches(p, texture_pat)

    def masks(ids_):
        kept = (ids_ > 0) & ~ignored[ids_]
        band = cv2.dilate(kept.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*(args.radius+6)+1,)*2)) > 0
        # inside one ignored or texture part (4 px from any other id): its
        # print, legends and wear are not geometry. Boundaries stay walked.
        same = ndimage.maximum_filter(ids_, 9) == ndimage.minimum_filter(ids_, 9)
        interior = same & (ids_ > 0) & (ignored[ids_] | texture[ids_])
        return kept, band & ~interior & ~occl

    def derive(m):
        et, owner, oth = model_edges(m['ids'], m['depth'], m['normal'], mesh_of)
        e = et > 0
        kept, valid = masks(m['ids'])
        m.update(et=et, owner=owner, oth=oth, me=e, mori=structure_orientation(e), valid=valid,
                 me_kept=e & ~ignored[owner] & ~occl)
        return m

    derive(m)
    cam = Camera(camera['exact'], W, H)
    # ---- alignment: residual global misalignment as a small similarity
    al = align(m['me_kept'], m['mori'], pe_strong & m['valid'], pori)
    al.pop('M')
    al = {'initial': al, 'camera_used': camera['exact']}
    print(f"  {view}: residual misalignment rms {al['initial']['rms_px']:.1f} px (t {al['initial']['tx']:+.1f},{al['initial']['ty']:+.1f}, "
          f"rot {al['initial']['rot_deg']:+.2f} deg, scale {al['initial']['scale']:.4f}); chamfer {al['initial']['chamfer_before']:.2f} -> {al['initial']['chamfer_after']:.2f}")
    al['compensated'] = None
    al['camera_resolve'] = False
    locked = args.locked_camera if args.locked_camera is not None else 'exact' in c.get('camera', {})
    al['locked'] = bool(locked)
    if locked and al['initial']['rms_px'] > args.align_max:
        # the comparison's camera is used as is (items keep their place from run to
        # run); the residual similarity is only reported
        al['warning'] = (f"residual misalignment {al['initial']['rms_px']:.1f} px rms > {args.align_max:g} px with the locked "
                         f"camera: part of the model may be misplaced, or the camera needs a landmark re-solve")
        print(f"  {view}: WARNING {al['warning']}")
    if al['initial']['rms_px'] > args.align_max and not args.no_compensate and not locked:
        # the camera itself: pose and focal against the photo edges, then a fresh render
        new, before, after, moved, p = refine_camera(cam, m['me_kept'], m['mori'], m['depth'], pe_strong & m['valid'], pori)
        al['camera_refine'] = {'chamfer_before': before, 'chamfer_after': after, 'rms_move_px': moved,
                               'rot_mrad': np.round(p[:3], 2).tolist(), 'move_cm': np.round(p[3:6], 2).tolist(),
                               'focal_change_pct': round(float(p[6]), 2), 'exact': new}
        print(f"  {view}: camera refine chamfer {before:.2f} -> {after:.2f} px, image moves {moved:.1f} px rms")
        al['camera_resolve'] = True
        if after < before*.97 and moved > args.align_max/2:
            camera = {'exact': new}
            m = derive(load(camera))
            cam = Camera(new, W, H)
            al['compensated'] = 'camera refine'
            al['camera_used'] = new
        res = align(m['me_kept'], m['mori'], pe_strong & m['valid'], pori, R=12)
        if res['rms_px'] > args.align_max:  # what is left: a 2D similarity warp of the model maps
            A = res['M'][:2]
            for k, flag, border in (('ids', cv2.INTER_NEAREST, 0), ('depth', cv2.INTER_NEAREST, float('inf')),
                                    ('normal', cv2.INTER_NEAREST, 0), ('shaded', cv2.INTER_LINEAR, (208, 205, 201))):
                m[k] = cv2.warpAffine(m[k], A, (W, H), flags=flag, borderValue=border)
            derive(m)
            cam.M = res['M']
            al['compensated'] = (al['compensated']+' + ' if al['compensated'] else '')+'similarity warp'
        res.pop('M')
        al['after'] = res
        al['after']['chamfer_now'] = align(m['me_kept'], m['mori'], pe_strong & m['valid'], pori, R=3)['chamfer_before']
        print(f"  {view}: after compensation ({al['compensated']}): residual {res['rms_px']:.1f} px, chamfer {al['after']['chamfer_now']:.2f}")
    al['rms_px'] = al['initial']['rms_px']
    ids, depth, shaded = m['ids'], m['depth'], m['shaded']
    et, owner, oth, me, mori, valid, me_kept = (m[k] for k in ('et', 'owner', 'oth', 'me', 'mori', 'valid', 'me_kept'))
    cached = all(renders_cached)

    # ---- the walk
    R = args.radius
    mchains, mcorners = trace(me_kept, min_len=args.min_len)
    ms = sample(mchains, mcorners, args.step)
    mxi = np.clip(np.rint(ms['xy']).astype(int), 0, [W-1, H-1])
    ms['part'] = owner[mxi[:, 1], mxi[:, 0]]
    ms['type'] = et[mxi[:, 1], mxi[:, 0]]
    # a sample whose pixel is not itself an edge pixel: take the nearest edge pixel's attributes
    _, (iy, ix) = ndimage.distance_transform_edt(~me_kept, return_indices=True)
    ny, nx = iy[mxi[:, 1], mxi[:, 0]], ix[mxi[:, 1], mxi[:, 0]]
    ms['part'] = owner[ny, nx]
    ms['other'] = oth[ny, nx]
    ms['type'] = et[ny, nx]
    keep = (ms['part'] > 0) & ~ignored[ms['part']] & ~ignored[ms['other']] & ~occl[mxi[:, 1], mxi[:, 0]] & \
        (mxi[:, 0] > 3) & (mxi[:, 0] < W-4) & (mxi[:, 1] > 3) & (mxi[:, 1] < H-4)
    ms = {k: v[keep] for k, v in ms.items()}
    target_p = pe_weak & valid
    m_off = consensus(ms, search(ms, target_p, pori, R, math.radians(args.max_angle)), args.tol)

    pchains, pcorners = trace(pe_strong & valid, min_len=args.min_len_photo)
    ps = sample(pchains, pcorners, args.step)
    pxi = np.clip(np.rint(ps['xy']).astype(int), 0, [W-1, H-1])
    near_ids = ids.copy()
    if (ids == 0).any():
        _, (jy, jx) = ndimage.distance_transform_edt(ids == 0, return_indices=True)
        near_ids = ids[jy, jx]
    ps['part'] = near_ids[pxi[:, 1], pxi[:, 0]]
    # photo edges are walked only on the model's silhouette (+3 px): background
    # clutter in the search band is not "missing in model"
    near_sil = cv2.dilate(((ids > 0) & ~ignored[ids]).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    keep = (ps['part'] > 0) & ~ignored[ps['part']] & valid[pxi[:, 1], pxi[:, 0]] & near_sil[pxi[:, 1], pxi[:, 0]]
    ps = {k: v[keep] for k, v in ps.items()}
    me_all = me & ~occl  # photo edges may be explained by any model edge, ignored parts included
    p_off = consensus(ps, search(ps, me_all, mori, R, math.radians(args.max_angle)), args.tol)

    # ---- depth for mm
    finite = np.isfinite(depth)
    if (~finite).any():
        _, (ky, kx) = ndimage.distance_transform_edt(~finite, return_indices=True)
        depth_f = depth[ky, kx]
    else:
        depth_f = depth

    ctx = {'view': view, 'W': W, 'H': H, 'cam': cam, 'parts': parts, 'depth': depth_f, 'photo': photo,
           'shaded': shaded, 'ids': ids, 'R': R, 'tol': args.tol}
    clusters = []
    clusters += cluster(ms, m_off, 'model', ctx, args)
    clusters += cluster(ps, p_off, 'photo', ctx, args)
    clusters += angle_items(ms, m_off, mchains, ctx, args)
    clusters += corner_items(mcorners, pcorners, ms, m_off, ctx, args, me_kept, pe_strong & valid, owner)
    # photo->model offsets duplicate model->photo offsets where they overlap
    model_off = [k for k in clusters if k['dir'] == 'model' and k['class'] in ('offset', 'angle')]
    clusters = [k for k in clusters if not (k['dir'] == 'photo' and k['class'] == 'offset' and any(
        overlap(k['bbox'], m['bbox'], 12) for m in model_off))]
    bad = np.isnan(m_off) | (np.abs(np.nan_to_num(m_off)) > args.tol)
    part_stats = {}
    for pid, b in zip(ms['part'], bad):
        n_b = part_stats.setdefault(int(pid), [0, 0])
        n_b[0] += 1
        n_b[1] += int(b)
    stats = {
        'model_samples': int(len(m_off)), 'photo_samples': int(len(p_off)),
        'model_matched_within_tol': float(np.mean(np.abs(np.nan_to_num(m_off, nan=99)) <= args.tol)),
        'photo_matched_within_tol': float(np.mean(np.abs(np.nan_to_num(p_off, nan=99)) <= args.tol)),
        'model_unmatched': float(np.mean(np.isnan(m_off))), 'photo_unmatched': float(np.mean(np.isnan(p_off))),
        'median_abs_offset_px': float(np.nanmedian(np.abs(m_off))) if np.isfinite(m_off).any() else None,
        'render_s': round(t_render, 1), 'render_cached': cached, 'analyse_s': round(time.time()-t0-t_render, 1)}
    overview(ctx, ms, m_off, ps, p_off, me_kept, pe_strong & valid, stamp_dir)
    return {'alignment': al, 'stats': stats, 'clusters': clusters, 'ctx': ctx, 'part_stats': part_stats,
            'edges': {'model': me_kept, 'photo': pe_strong & valid, 'photo_weak': target_p}}


def overlap(a, b, pad):
    return not (a[2]+pad < b[0] or b[2]+pad < a[0] or a[3]+pad < b[1] or b[3]+pad < a[1])


# ----------------------------------------------------------------- clustering
GEOM_PTS = 24  # points kept per segment for matching items between runs


def _decimate(a, n=GEOM_PTS):
    a = np.asarray(a, float).reshape(-1, 2)
    return a if len(a) <= n else a[np.linspace(0, len(a)-1, n).round().astype(int)]


def seg_geom(ctx, model_xy, photo_xy, normal):
    """Where a segment is, for matching items between runs: its model-side
    image points (a model edge; None for a photo edge the model lacks), its
    photo-side image points (the photo edge; None for a model edge with no
    photo edge), the 3D points of its model side from the render depth, and its
    image normal. Photo-side points do not move with the camera; model-side
    points are re-projected from the 3D points when the cameras differ."""
    W, H = ctx['W'], ctx['H']
    g = {'normal': np.round(normal, 3).tolist()}
    anchor = None
    if model_xy is not None and len(model_xy):
        m = _decimate(model_xy)
        g['mpts'] = m.round(1).tolist()
        anchor = m
    if photo_xy is not None and len(photo_xy):
        p = _decimate(photo_xy)
        g['ppts'] = p.round(1).tolist()
        anchor = p if anchor is None else anchor
    xi = np.clip(np.rint(anchor).astype(int), 0, [W-1, H-1])
    z = ctx['depth'][xi[:, 1], xi[:, 0]]
    g['wpts'] = ctx['cam'].backproject(anchor, z).round(4).tolist()
    g['wpts_side'] = 'model' if 'mpts' in g else 'photo'
    return g


def axis_move(ctx, xy, normal, t_px):
    """World axis whose image motion best explains moving the model edge at xy
    by t_px along `normal`, and the mm along it. Returns (axis, mm, alignment, alts)."""
    cam = ctx['cam']
    x, y = np.clip(np.rint(xy).astype(int), 0, [ctx['W']-1, ctx['H']-1])
    z = ctx['depth'][y, x]
    X = cam.backproject(xy, z)[0]
    uv0 = cam.project(X)[0]
    res = []
    for name, a in AXES.items():
        if name[0] == '-':
            continue
        J = (cam.project(X+np.array(a)*.001)[0]-uv0)  # px per mm
        jn = float(J@normal)
        nrm = float(np.linalg.norm(J))
        if nrm < 1e-6 or abs(jn) < 1e-6:
            continue
        mm = t_px/jn
        res.append((abs(jn)/nrm*min(1, nrm/.3), name[1], mm, abs(jn)/nrm))
    res.sort(reverse=True)
    if not res:
        return None, None, 0, []
    best = res[0]
    ax = ('+' if best[2] > 0 else '-')+best[1]
    alts = [(('+' if r[2] > 0 else '-')+r[1], abs(r[2])) for r in res[1:] if r[3] > .5]
    return ax, abs(best[2]), best[3], alts


def make_cluster(cls, direction, idx, s, off, ctx, conf):
    xy = s['xy'][idx]
    step_len = np.r_[0, np.hypot(*np.diff(xy, axis=0).T)]
    length_px = float(step_len.sum()+4)
    W, H = ctx['W'], ctx['H']
    xi = np.clip(np.rint(xy).astype(int), 0, [W-1, H-1])
    z = ctx['depth'][xi[:, 1], xi[:, 0]]
    mmpp = ctx['cam'].mm_per_px(np.median(z))
    parts = s['part'][idx]
    vals, counts = np.unique(parts, return_counts=True)
    pid = int(vals[np.argmax(counts)])
    o = off[idx]
    t = float(np.nanmedian(o)) if np.isfinite(o).any() else None
    c = xy.mean(0)
    nvec = s['n'][idx].mean(0)
    nvec /= np.linalg.norm(nvec)+1e-9
    k = {'class': cls, 'dir': direction, 'view': ctx['view'], 'part_id': pid,
         'samples': idx.tolist(), 'xy': xy.round(1).tolist(), 'offsets': [None if not np.isfinite(v) else float(v) for v in o],
         'centroid_px': c.round(1).tolist(), 'bbox': [float(xy[:, 0].min()), float(xy[:, 1].min()), float(xy[:, 0].max()), float(xy[:, 1].max())],
         'length_px': length_px, 'length_mm': length_px*mmpp, 'mm_per_px': mmpp, 'offset_px': t,
         'offset_mm': None if t is None else abs(t)*mmpp, 'normal': nvec.round(3).tolist(), 'conf': conf,
         'world_m': ctx['cam'].backproject(c, float(np.median(z)))[0].round(4).tolist()}
    if 'type' in s:
        tv, tc = np.unique(s['type'][idx], return_counts=True)
        k['edge_type'] = TYPES.get(int(tv[np.argmax(tc)]), '?')
        ov, oc = np.unique(s['other'][idx], return_counts=True)
        k['other_part_id'] = int(ov[np.argmax(oc)])
    if t is not None and direction == 'model':
        ax, mm, alignq, alts = axis_move(ctx, c, nvec, t)
        k['move'] = {'axis': ax, 'mm': mm, 'alignment': alignq, 'alternatives': alts}
    elif t is not None and direction == 'photo':  # photo edge at p, model edge at p + t n: move model by -t
        ax, mm, alignq, alts = axis_move(ctx, c+t*nvec, nvec, -t)
        k['move'] = {'axis': ax, 'mm': mm, 'alignment': alignq, 'alternatives': alts}
    # photo vs model brightness around the segment (an opening shows dark in the photo)
    pad = 6
    x0, y0 = max(0, int(k['bbox'][0])-pad), max(0, int(k['bbox'][1])-pad)
    x1, y1 = min(W, int(k['bbox'][2])+pad+1), min(H, int(k['bbox'][3])+pad+1)
    pl = cv2.cvtColor(ctx['photo'][y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).mean()
    ml = cv2.cvtColor(ctx['shaded'][y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).mean()
    k['luma_photo'], k['luma_model'] = round(float(pl), 1), round(float(ml), 1)
    n_s = s['n'][idx]
    fin = np.isfinite(o)
    shifted = xy[fin]+o[fin][:, None]*n_s[fin]
    if direction == 'model':  # model edge at xy; matched photo edge at xy + t n
        k['geom'] = seg_geom(ctx, xy, shifted if cls in ('offset', 'angle') else None, nvec)
    else:  # photo edge at xy; matched model edge at xy + t n
        k['geom'] = seg_geom(ctx, shifted if cls == 'offset' else None, xy, nvec)
    return k


def cluster(s, off, direction, ctx, args):
    """Consecutive bad samples along a chain -> segments."""
    out = []
    tol = args.tol
    order = np.lexsort((s['arc'], s['chain']))
    bad_kind = np.where(np.isnan(off), 2, np.where(np.abs(np.nan_to_num(off)) > tol, 1, 0))
    run = []

    def flush():
        if not run:
            return
        idx = np.array(run)
        kind = bad_kind[idx[0]]
        min_n = args.min_run if kind == 1 else args.min_run_unmatched
        if len(idx) >= min_n:
            if kind == 1:
                cls = 'offset'
                conf = .9
            else:
                cls = 'extra' if direction == 'model' else 'missing'
                conf = .8 if direction == 'model' else .5
            if direction == 'model':
                conf *= float(np.mean([TYPE_CONF.get(int(v), .6) for v in s['type'][idx]]))
            out.append(make_cluster(cls, direction, idx, s, off, ctx, conf))
        run.clear()

    prev = None
    for i in order:
        if bad_kind[i] == 0:
            flush()
            prev = None
            continue
        if prev is not None:
            same = (s['chain'][i] == s['chain'][prev] and bad_kind[i] == bad_kind[prev]
                    and s['part'][i] == s['part'][prev] and s['arc'][i]-s['arc'][prev] <= 2*args.step)
            if same and bad_kind[i] == 1:
                same = np.sign(off[i]) == np.sign(off[prev]) and abs(off[i]-off[prev]) <= 5
            if not same:
                flush()
        run.append(i)
        prev = i
    flush()
    return out


def angle_items(s, off, chains, ctx, args):
    """Chain segments whose matched offset changes linearly along the edge: the
    model edge is rotated against the photo's."""
    out = []
    for ci in np.unique(s['chain']):
        idx = np.flatnonzero((s['chain'] == ci) & np.isfinite(off))
        if len(idx) < 10:
            continue
        idx = idx[np.argsort(s['arc'][idx])]
        a = s['arc'][idx].astype(float)
        o = off[idx]
        A = np.c_[a, np.ones_like(a)]
        (b, c0), *_ = np.linalg.lstsq(A, o, rcond=None)
        pred = A@[b, c0]
        resid = np.sqrt(np.mean((o-pred)**2))
        span = abs(b)*(a[-1]-a[0])
        ss = np.sum((o-o.mean())**2)
        r2 = 1-np.sum((o-pred)**2)/ss if ss > 0 else 0
        if span >= max(6, 2.5*args.tol) and resid <= 2 and r2 > .7:
            k = make_cluster('angle', 'model', idx, s, off, ctx, .8)
            k['angle_deg'] = math.degrees(math.atan(b))
            k['offset_range_px'] = [float(pred[0]), float(pred[-1])]
            out.append(k)
    return out


def corner_items(mc, pc, s, off, ctx, args, me, pe, owner):
    """Mutual-nearest model/photo corners displaced more than the tolerance."""
    from scipy.spatial import cKDTree
    out = []
    if not len(mc) or not len(pc):
        return out
    tm, tp = cKDTree(mc), cKDTree(pc)
    d, j = tp.query(mc, distance_upper_bound=args.radius*.8)
    d2, i2 = tm.query(pc)
    W, H = ctx['W'], ctx['H']
    for i, (dist, jj) in enumerate(zip(d, j)):
        if not np.isfinite(dist) or i2[jj] != i or dist <= max(args.tol+1, 4):
            continue
        x, y = np.clip(np.rint(mc[i]).astype(int), 0, [W-1, H-1])
        # strong corners only: enough edge on both sides in both images
        if me[max(0, y-10):y+11, max(0, x-10):x+11].sum() < 18:
            continue
        px, py = np.clip(np.rint(pc[jj]).astype(int), 0, [W-1, H-1])
        if pe[max(0, py-10):py+11, max(0, px-10):px+11].sum() < 18:
            continue
        win = owner[max(0, y-2):y+3, max(0, x-2):x+3]
        win = win[win > 0]
        if not len(win):
            continue
        pid = int(np.bincount(win).argmax())
        z = ctx['depth'][y, x]
        mmpp = ctx['cam'].mm_per_px(z)
        dv = pc[jj]-mc[i]
        nvec = dv/np.linalg.norm(dv)
        ax, mm, alignq, alts = axis_move(ctx, mc[i], nvec, float(np.linalg.norm(dv)))
        out.append({'class': 'corner', 'dir': 'model', 'view': ctx['view'], 'part_id': pid, 'samples': [],
                    'xy': [mc[i].round(1).tolist()], 'photo_xy': pc[jj].round(1).tolist(), 'offsets': [float(dist)],
                    'centroid_px': mc[i].round(1).tolist(), 'bbox': [float(mc[i][0]), float(mc[i][1]), float(mc[i][0]), float(mc[i][1])],
                    'length_px': 0, 'length_mm': 0, 'mm_per_px': mmpp, 'offset_px': float(dist), 'offset_mm': float(dist*mmpp),
                    'displacement_px': dv.round(1).tolist(), 'normal': nvec.round(3).tolist(), 'conf': .6,
                    'world_m': ctx['cam'].backproject(mc[i], z)[0].round(4).tolist(),
                    'move': {'axis': ax, 'mm': mm, 'alignment': alignq, 'alternatives': alts},
                    'luma_photo': None, 'luma_model': None,
                    'geom': seg_geom(ctx, mc[i][None], pc[jj][None], nvec) | {'corner': True}})
    return out


# ----------------------------------------------------------------- items
def severity(k, R):
    if k['class'] == 'corner':
        return 15*k['offset_mm']*k['conf']
    if k['class'] in ('extra', 'missing'):
        return k['length_mm']*R*k['mm_per_px']*k['conf']
    return k['length_mm']*(k['offset_mm'] or 0)*k['conf']


def describe(item, parts_by_view):
    text = describe_core(item)
    share = item.get('part_bad_share')
    if share is not None:
        text += f" Across the view(s), {share:.0%} of this part's walked model edge disagrees with the photo."
    if ' or ' in item['part']:
        text += f" (The build welded touching parts into one island here; the part is one of: {item['part']}.)"
    return text


def describe_core(item):
    p, cls = item['part'], item['class']
    views = ', '.join(item['views'])
    mm = item.get('offset_mm')
    mv = item.get('move') or {}
    move = (f"move it about {mv['mm']:.0f} mm {AXIS_WORDS.get(mv['axis'], mv['axis'])}"
            + (f" (or {', '.join(f'{m:.0f} mm {AXIS_WORDS.get(a, a)}' for a, m in mv['alternatives'][:2])})" if mv.get('alternatives') else '')
            ) if mv.get('axis') else ''
    where = 'at x {:+.0f}, y {:+.0f}, z {:+.0f} mm'.format(*(np.array(item['world_m'])*1000))
    luma = ''
    if item.get('luma_photo') is not None and item['luma_model'] is not None:
        d = item['luma_photo']-item['luma_model']
        if d < -35:
            luma = ' The photo is much darker here than the render (an opening, recess or shadow where the model shows a lit surface).'
        elif d > 35:
            luma = ' The photo is much brighter here than the render.'
    other = item.get('other_part')
    against = f" against '{other}'" if other else ''
    et = item.get('edge_type') or ''
    if cls == 'extra':
        return (f"Part '{p}' ({item['group']}) has {item['length_mm']:.0f} mm of {et} edge{against} in {views} {where} "
                f"with no photo edge of that orientation within +-{item['radius_mm']:.0f} mm: likely extra or misplaced "
                f"geometry (the photo has no edge here).{luma} Check whether this part exists in the photo, and if so where.")
    if cls == 'missing':
        return (f"The photo shows a {item['length_mm']:.0f} mm edge over part '{p}' ({item['group']}) in {views} {where} "
                f"that the model lacks (no model edge within +-{item['radius_mm']:.0f} mm): a step, gap, opening or separate "
                f"part is missing, or the model's edge is further off than the search radius.{luma}")
    if cls == 'offset':
        return (f"Part '{p}' {et} edge{against} is {mm:.0f} mm ({abs(item['offset_px']):.1f} px) off the photo's over "
                f"{item['length_mm']:.0f} mm in {views} {where}; to match, {move}.{luma}")
    if cls == 'angle':
        return (f"Part '{p}' {et} edge{against} is rotated {item['angle_deg']:+.1f} deg in the image against the photo's over "
                f"{item['length_mm']:.0f} mm in {views} {where} (offset runs {item['offset_range_px'][0]:+.0f} to "
                f"{item['offset_range_px'][1]:+.0f} px): an angle or slope differs; at the far end {move}.")
    if cls == 'corner':
        return (f"A corner of part '{p}' is {mm:.0f} mm ({item['offset_px']:.1f} px) from the photo's matching corner in "
                f"{views} {where}; {move}.")
    return ''


def build_items(results, args, model_id, glb_sha, cfg):
    """Clusters -> backlog items: one item per part, class and move axis and
    per place (clusters within 40 px in a view, or within 80 mm in 3D across
    views, join). Severity: the clusters' sum, times (0.5 + the share of the
    part's walked edge that is bad), the config weight, and +50% per extra view."""
    allk = []
    for view, r in results.items():
        parts = r['ctx']['parts']
        for k in r['clusters']:
            p = parts.get(k['part_id'], {})
            k['part'] = p.get('part', '?')
            k['group'] = p.get('group', '')
            k['mesh'] = p.get('mesh', '')
            k['exact_name'] = p.get('exact_name', True)
            k['other_part'] = parts.get(k.get('other_part_id', 0), {}).get('part') if k.get('other_part_id') else None
            k['radius_mm'] = args.radius*k['mm_per_px']
            k['severity'] = severity(k, args.radius)
            n, b = r['part_stats'].get(k['part_id'], [0, 0])
            k['part_bad_share'] = b/n if n else 1.0
            k['axis'] = (k.get('move') or {}).get('axis') if k['class'] in ('offset', 'corner') else None
            allk.append(k)
    weights = cfg.get('weights', {})

    def weight(k):
        w = 1.0
        for pat, v in weights.items():
            if any(fnmatch.fnmatchcase(n, pat) for n in (k['part'], k['mesh'], k['group'])):
                w = min(w, v)
        return w

    # link clusters into items
    parent = list(range(len(allk)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    by_key = {}
    for i, k in enumerate(allk):
        by_key.setdefault((k['part'], k['class'], k['axis']), []).append(i)
    for idx in by_key.values():
        for x in range(len(idx)):
            for y in range(x+1, len(idx)):
                a, b = allk[idx[x]], allk[idx[y]]
                if a['view'] == b['view']:
                    near = overlap(a['bbox'], b['bbox'], 40)
                else:
                    near = np.linalg.norm(np.subtract(a['world_m'], b['world_m'])) < .08
                if near:
                    parent[find(idx[x])] = find(idx[y])
    comps = {}
    for i in range(len(allk)):
        comps.setdefault(find(i), []).append(allk[i])
    items = []
    for ks in comps.values():
        top = max(ks, key=lambda k: k['severity'])
        per_view = {}
        sev = 0
        for k in ks:
            per_view.setdefault(k['view'], []).append(k)
        pv_out = {}
        for v, vk in per_view.items():
            vk.sort(key=lambda k: -k['severity'])
            offs = [k['offset_mm'] for k in vk if k.get('offset_mm') is not None]
            w = [max(k['length_mm'], 1) for k in vk if k.get('offset_mm') is not None]
            s_v = sum(k['severity'] for k in vk)*(.5+vk[0]['part_bad_share'])
            pv_out[v] = {'segments': len(vk), 'length_mm': round(sum(k['length_mm'] for k in vk), 1),
                         'offset_mm': round(float(np.average(offs, weights=w)), 1) if offs else None,
                         'offset_px': round(float(np.average([abs(k['offset_px']) for k in vk if k.get('offset_px') is not None], weights=w)), 1) if offs else None,
                         'centroid_px': vk[0]['centroid_px'], 'severity': round(s_v, 1),
                         'part_bad_share': round(vk[0]['part_bad_share'], 2), 'clusters': vk}
            sev += s_v
        n_views = len(pv_out)
        sev *= (1+.5*(n_views-1))*weight(top)
        conf = float(np.mean([k['conf'] for k in ks]))
        conf = min(1, conf*(1+.25*(n_views-1)))
        if not top['exact_name']:
            conf *= .9
        offs = [pv['offset_mm'] for pv in pv_out.values() if pv['offset_mm'] is not None]
        item = {'part': top['part'], 'group': top['group'], 'mesh': top['mesh'], 'class': top['class'], 'views': sorted(pv_out),
                'severity': round(sev, 1), 'confidence': round(conf, 2),
                'length_mm': round(sum(pv['length_mm'] for pv in pv_out.values()), 1),
                'offset_mm': round(float(np.mean(offs)), 1) if offs else None,
                'offset_px': round(float(np.mean([pv['offset_px'] for pv in pv_out.values() if pv['offset_px'] is not None])), 1) if offs else None,
                'move': top.get('move'), 'edge_type': top.get('edge_type'), 'other_part': top.get('other_part'),
                'world_m': top['world_m'], 'radius_mm': top['radius_mm'], 'luma_photo': top.get('luma_photo'),
                'luma_model': top.get('luma_model'), 'angle_deg': top.get('angle_deg'), 'offset_range_px': top.get('offset_range_px'),
                'part_bad_share': round(max(pv['part_bad_share'] for pv in pv_out.values()), 2), 'weight': weight(top),
                'per_view': pv_out}
        grid = np.round(np.array(top['world_m'])/.05).astype(int).tolist()
        item['key'] = f"{top['class']}|{top['part']}|{top['axis'] or ''}|{grid[0]},{grid[1]},{grid[2]}"
        items.append(item)
    items.sort(key=lambda i: -i['severity'])
    for n, it in enumerate(items, 1):
        it['id'] = f'{model_id}-{n:03d}'
        it['description'] = describe(it, None)
    return items



def build_hotspots(items, results, model_id, link_m=.07):
    """Regions: items of the same assembly (group) whose 3D positions chain
    within link_m. Many parts disagreeing in one place (an assembly built
    wrong) outrank one long but slightly offset edge."""
    parent = list(range(len(items)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    pos = [np.array(it['world_m']) for it in items]
    for i in range(len(items)):
        for j in range(i+1, len(items)):
            if items[i]['group'] == items[j]['group'] and np.linalg.norm(pos[i]-pos[j]) < link_m:
                parent[find(i)] = find(j)
    member_of = {i: find(i) for i in range(len(items))}
    comps = {}
    for i, it in enumerate(items):
        comps.setdefault(member_of[i], []).append(it)
    hot = []
    for members in comps.values():
        members.sort(key=lambda it: -it['severity'])
        sev = sum(it['severity'] for it in members)
        parts = []
        for it in members:
            if it['part'] not in parts:
                parts.append(it['part'])
        classes = {}
        for it in members:
            classes[it['class']] = classes.get(it['class'], 0)+1
        views = sorted({v for it in members for v in it['views']})
        P = np.array([it['world_m'] for it in members])
        w = np.array([it['severity'] for it in members], float)+1e-6  # items of severity 0 (zero-length)
        c = (P*w[:, None]).sum(0)/w.sum()
        share = float(np.average([it['part_bad_share'] for it in members], weights=w))
        dark = [it for it in members if it.get('luma_photo') is not None and it['luma_model'] is not None
                and it['luma_photo']-it['luma_model'] < -35]
        text = (f"{len(members)} discrepancies on {len(parts)} part(s) of '{members[0]['group']}' around "
                f"x {c[0]*1000:+.0f}, y {c[1]*1000:+.0f}, z {c[2]*1000:+.0f} mm, seen in {', '.join(views)}: "
                + ', '.join(f'{n} {k}' for k, n in sorted(classes.items(), key=lambda kv: -kv[1]))
                + f". {share:.0%} of these parts' walked edges disagree with the photo"
                + ("; the photo is much darker than the render over part of it (an opening or recess the model fills)" if dark else '')
                + f". Parts, worst first: {', '.join(parts[:8])}{' ...' if len(parts) > 8 else ''}. "
                + f"Worst item: {members[0]['description']}")
        hot.append({'severity': round(sev, 1), 'group': members[0]['group'], 'parts': parts, 'views': views,
                    'classes': classes, 'world_m': c.round(4).tolist(), 'bad_share': round(share, 2),
                    'items': [it['id'] for it in members], 'description': text, '_members': members})
    hot.sort(key=lambda h: -h['severity'])
    for n, h in enumerate(hot, 1):
        h['id'] = f'{model_id}-H{n:02d}'
    return hot


def hotspot_crop(h, results, out):
    members = h['_members']
    best = {}
    for it in members:
        for v, pv in it['per_view'].items():
            best[v] = best.get(v, 0)+pv['severity']
    v = max(best, key=best.get)
    r = results[v]
    ctx = r['ctx']
    ks = [k for it in members for k in it['per_view'].get(v, {}).get('clusters', [])]
    pts = np.concatenate([np.array(k['xy']) for k in ks]+[np.array(k['photo_xy'])[None] for k in ks if 'photo_xy' in k])
    lo, hi = np.percentile(pts, 2, axis=0), np.percentile(pts, 98, axis=0)
    pad = max(40, ctx['R']*2)
    x0, y0 = np.maximum(0, lo-pad).astype(int)
    x1, y1 = np.minimum([ctx['W'], ctx['H']], hi+pad).astype(int)
    return draw_sheet(f"{h['id']} hotspot | {h['group']} | {v} | {len(members)} items", ks, ctx, r, (x0, y0, x1, y1),
                      out/'items'/f"{h['id']}.jpg"), v


# ----------------------------------------------------------------- pictures
def overlay_base(photo):
    g = cv2.cvtColor(cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return (g*.45).astype(np.uint8)


def overview(ctx, ms, m_off, ps, p_off, me, pe, out):
    img = overlay_base(ctx['photo'])
    img[pe] = (60, 60, 230)
    img[me] = (230, 210, 0)
    img[pe & cv2.dilate(me.astype(np.uint8), np.ones((3, 3))).astype(bool)] = (255, 255, 255)
    for (x, y), o in zip(ms['xy'], m_off):
        col = (0, 200, 0) if np.isfinite(o) and abs(o) <= ctx['tol'] else ((0, 165, 255) if np.isfinite(o) else (255, 0, 255))
        cv2.circle(img, (int(x), int(y)), 1, col, -1)
    (out/'views').mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out/'views'/f"{ctx['view']}-walk.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 88])


def item_crop(item, results, out):
    v = max(item['per_view'], key=lambda vv: item['per_view'][vv]['severity'])
    r = results[v]
    ctx = r['ctx']
    ks = item['per_view'][v]['clusters']
    pts = np.concatenate([np.array(k['xy']) for k in ks[:6]])
    c = np.array(ks[0]['centroid_px'])
    lo, hi = pts.min(0), pts.max(0)
    if np.any(hi-lo > 520):
        p0 = np.array(ks[0]['xy'])
        lo, hi = p0.min(0), p0.max(0)
    pad = max(50, ctx['R']*2)
    x0, y0 = (np.maximum(0, np.minimum(lo, c)-pad)).astype(int)
    x1, y1 = (np.minimum([ctx['W'], ctx['H']], np.maximum(hi, c)+pad)).astype(int)
    if x1-x0 < 160:
        x0, x1 = max(0, int(c[0])-80), min(ctx['W'], int(c[0])+80)
    if y1-y0 < 160:
        y0, y1 = max(0, int(c[1])-80), min(ctx['H'], int(c[1])+80)
    title = f"{item['id']} {item['class']} | {item['part']} | {v} | {item.get('offset_mm') or item['length_mm']:.0f} mm"
    draw_sheet(title, ks, ctx, r, (x0, y0, x1, y1), out/'items'/f"{item['id']}.jpg")
    return f"items/{item['id']}.jpg", [int(x0), int(y0), int(x1), int(y1)], v


def draw_sheet(title, ks, ctx, r, box, path):
    """photo | model | overlay (photo edges red, model edges cyan; green arrows
    model -> photo; magenta x: model edge with no photo edge; orange x: photo
    edge with no model edge; yellow ring + arrow: corner)."""
    x0, y0, x1, y1 = (int(v) for v in box)
    photo = ctx['photo'][y0:y1, x0:x1].copy()
    model = ctx['shaded'][y0:y1, x0:x1].copy()
    ov = overlay_base(ctx['photo'])[y0:y1, x0:x1].copy()
    ov[r['edges']['photo'][y0:y1, x0:x1]] = (60, 60, 230)
    ov[r['edges']['model'][y0:y1, x0:x1]] = (230, 210, 0)
    s = max(1.0, 300/max(1, y1-y0))
    s = min(s, 900/max(1, x1-x0), 4)
    photo = cv2.resize(photo, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    model = cv2.resize(model, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    ov = cv2.resize(ov, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
    P = lambda xy: (int((xy[0]-x0)*s), int((xy[1]-y0)*s))
    for k in ks:
        n = np.array(k['normal'])
        for xy, o in zip(k['xy'], k['offsets']):
            xy = np.array(xy)
            if k['class'] == 'corner':
                cv2.arrowedLine(ov, P(xy), P(k['photo_xy']), (0, 255, 0), 2, tipLength=.25)
                cv2.circle(ov, P(xy), 5, (0, 255, 255), 2)
            elif o is None:
                col = (255, 0, 255) if k['dir'] == 'model' else (0, 140, 255)
                cv2.drawMarker(ov, P(xy), col, cv2.MARKER_TILTED_CROSS, 7, 2)
            else:
                a, b = (xy, xy+o*n) if k['dir'] == 'model' else (xy+o*n, xy)
                cv2.arrowedLine(ov, P(a), P(b), (0, 255, 0), 1, tipLength=.3)
    sep = np.full((photo.shape[0], 6, 3), 255, np.uint8)
    sheet = np.hstack([photo, sep, model, sep, ov])
    bar = np.full((26, sheet.shape[1], 3), 32, np.uint8)
    cv2.putText(bar, title[:150], (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA)
    sheet = np.vstack([bar, sheet])
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return f"items/{path.name}"



def items_overview(items, results, out, n=25):
    for v, r in results.items():
        img = overlay_base(r['ctx']['photo'])
        img = cv2.addWeighted(img, .6, (r['ctx']['shaded']*.4).astype(np.uint8), .4, 0)
        for it in items[:n]:
            pv = it['per_view'].get(v)
            if not pv:
                continue
            for k in pv['clusters'][:4]:
                pts = np.array(k['xy']).astype(int)
                col = {'offset': (0, 255, 0), 'extra': (255, 0, 255), 'missing': (0, 140, 255), 'corner': (0, 255, 255), 'angle': (255, 255, 0)}[k['class']]
                for p in pts:
                    cv2.circle(img, tuple(p), 2, col, -1)
            c = tuple(int(x) for x in pv['centroid_px'])
            cv2.putText(img, it['id'].split('-')[-1], (c[0]+4, c[1]-4), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(str(out/'views'/f'{v}-items.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 88])


# ----------------------------------------------------------------- reports
def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not math.isfinite(float(o)) else round(float(o), 4)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def write_reports(out, model, glb, glb_sha, results, items, dropped, args, t_total, hot):
    def slim(it):
        d = {k: v for k, v in it.items() if k != 'per_view'}
        d['per_view'] = {v: {kk: vv for kk, vv in pv.items() if kk != 'clusters'} | {
            'segments_detail': [{kk: k[kk] for kk in ('class', 'dir', 'centroid_px', 'bbox', 'length_mm', 'offset_px', 'offset_mm', 'edge_type', 'world_m', 'move', 'normal', 'geom') if kk in k}
                                for k in pv['clusters'][:40]]} for v, pv in it['per_view'].items()}
        return d
    backlog = {'model': model['id'], 'name': model.get('name'), 'generated': datetime.now().isoformat(timespec='seconds'),
               'glb': str(Path(glb).relative_to(ROOT)) if str(glb).startswith(str(ROOT)) else str(glb), 'glb_sha256_12': glb_sha,
               'settings': {k: getattr(args, k) for k in ('radius', 'tol', 'step', 'max_angle', 'align_max', 'canny_lo', 'canny_hi', 'sigma', 'min_run', 'min_run_unmatched')},
               'views': {v: {'alignment': r['alignment'], 'stats': r['stats']} for v, r in results.items()},
               'run_seconds': round(t_total, 1),
               'hotspots': [{k: v for k, v in h.items() if k != '_members'} for h in hot],
               'items': [slim(i) for i in items],
               'suppressed': [{'key': i['key'], 'id': i['id'], 'reason': i['suppressed']} for i in dropped]}
    (out/'backlog.json').write_text(json.dumps(clean(backlog), indent=1))
    lines = [f"# Edge-walk audit: {model.get('name', model['id'])}", '',
             f"GLB `{backlog['glb']}` sha256 `{glb_sha}`; {backlog['generated']}; {len(items)} items "
             f"({len(dropped)} suppressed); run {t_total:.0f} s.", '',
             '## Alignment', '',
             'Residual global misalignment as a similarity fit of model edges to photo edges (rms image motion), '
             'the compensation applied, and what is left after it. Chamfer: mean truncated oriented distance, px.', '',
             '| view | residual rms px | shift px | rot deg | scale | compensated | camera refine chamfer | after: rms px, chamfer | camera re-solve |',
             '|---|---|---|---|---|---|---|---|---|']
    for v, r in results.items():
        a = r['alignment']
        i = a['initial']
        cr = a.get('camera_refine')
        af = a.get('after')
        crs = '%.2f -> %.2f' % (cr['chamfer_before'], cr['chamfer_after']) if cr else '-'
        afs = '%.1f, %.2f' % (af['rms_px'], af['chamfer_now']) if af else '-'
        lines.append(f"| {v} | {i['rms_px']:.1f} | {i['tx']:+.1f}, {i['ty']:+.1f} | {i['rot_deg']:+.2f} | {i['scale']:.4f} | "
                     f"{'locked camera' if a.get('locked') else (a['compensated'] or 'no')} | {crs} | {afs} | "
                     f"{'FLAG' if a['camera_resolve'] else ('WARN > %g px' % args.align_max if a.get('warning') else '-')} |")
    for v, r in results.items():
        cr = r['alignment'].get('camera_refine')
        if cr:
            lines += ['', f"Refined camera for {v} (for a re-solve; check it with scripts/landmark_fit/score.py before using it):", '',
                      '```json', json.dumps({'exact': {k: (np.round(x, 5).tolist() if isinstance(x, list) else round(x, 4)) for k, x in cr['exact'].items()}}), '```']
    lines += ['', 'Walk overviews: ' + ', '.join(f'[{v}](views/{v}-walk.jpg) [{v} items](views/{v}-items.jpg)' for v in results), '',
              '## Hotspots (regions, by summed severity)', '',
              'Items of one assembly chained within 7 cm of each other in 3D. Fix a hotspot as one task; its items are the evidence.', '']
    for h in hot[:20]:
        lines += [f"### {h['id']}: {h['group']} ({len(h['items'])} items; {', '.join(h['views'])}; severity {h['severity']:.0f})", '',
                  h['description'], '', f"Items: {', '.join(h['items'][:20])}", '', f"![{h['id']}]({h.get('crop', '')})", '']
    lines += ['## Backlog items (by severity)', '']
    for it in items:
        mm = f"{it['offset_mm']:.0f} mm" if it.get('offset_mm') is not None else f"{it['length_mm']:.0f} mm long"
        lines += [f"### {it['id']} {it['class']}: {it['part']} ({mm}; {', '.join(it['views'])}; severity {it['severity']:.0f}, confidence {it['confidence']:.2f})",
                  '', it['description'], '', f"![{it['id']}]({it['crop']})", '']
    (out/'report.md').write_text('\n'.join(lines))
    rows = '\n'.join(
        f"<tr><td>{it['id']}<br><b>{it['class']}</b><br>sev {it['severity']:.0f}<br>conf {it['confidence']:.2f}</td>"
        f"<td><b>{it['part']}</b><br><small>{it['group']}</small><br>{', '.join(it['views'])}<br>"
        f"{(str(round(it['offset_mm'])) + ' mm') if it.get('offset_mm') is not None else ''}</td>"
        f"<td>{it['description']}<br><a href='{it['crop']}'><img src='{it['crop']}' style='max-width:900px'></a></td></tr>"
        for it in items)
    head = ''.join(f"<li>{v}: residual rms {r['alignment']['rms_px']:.1f} px, compensated {r['alignment']['compensated']}; "
                   f"<a href='views/{v}-walk.jpg'>walk</a> <a href='views/{v}-items.jpg'>items</a></li>" for v, r in results.items())
    (out/'report.html').write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Edge audit {model['id']}</title>
<style>body{{font:14px system-ui;margin:20px}}td{{vertical-align:top;border-top:1px solid #ccc;padding:6px}}</style></head><body>
<h1>Edge-walk audit: {model.get('name', model['id'])}</h1><p>GLB {backlog['glb']} sha256 {glb_sha}, {backlog['generated']}, run {t_total:.0f} s</p>
<ul>{head}</ul><table>{rows}</table></body></html>""")


# ----------------------------------------------------------------- batches, cameras, re-audit
def source_refs(part, cfg):
    """Where a part is made in the model's scene script: [(file:line, text)]."""
    src = cfg.get('source')
    if not src or not (ROOT/src).is_file():
        return []
    lines = (ROOT/src).read_text().split('\n')
    prefix = cfg.get('name_prefix', '')
    refs = []
    for name in part.split(' or '):
        base = name.rsplit('.', 1)[0] if name.rsplit('.', 1)[-1].isdigit() else name
        bare = base[len(prefix):] if prefix and base.startswith(prefix) else base
        for i, l in enumerate(lines, 1):
            if f"'{bare}'" in l or f"'{base}'" in l or f'"{bare}"' in l:
                refs.append({'part': name, 'where': f'{src}:{i}', 'code': l.strip()[:160]})
                break
        else:
            refs.append({'part': name, 'where': f'{src}: not found by name in the current source (removed, renamed, or built in a loop)', 'code': ''})
    return refs


def category(item, cfg):
    for name, pats in cfg.get('batch_groups', []):
        if any(fnmatch.fnmatchcase(n, p) for p in pats for n in (item['part'], item['mesh'], item['group'])):
            return name
    return item['group'] or 'other'


def camera_suspect(item, results, args):
    """Why an item looks like a camera error rather than geometry, or None:
    the two views ask for opposite moves of the same part, or one view sees
    the part fine while the other does not."""
    pv = item['per_view']
    if len(pv) >= 2:
        moves = [(v, pv[v]['clusters'][0].get('move') or {}) for v in pv]
        moves = [(v, m) for v, m in moves if m.get('axis')]
        for i in range(len(moves)):
            for j in range(i+1, len(moves)):
                (va, a), (vb, b) = moves[i], moves[j]
                if a['axis'][1] == b['axis'][1] and a['axis'][0] != b['axis'][0] and min(a['mm'], b['mm']) > 2*args.tol:
                    return (f"{va} asks for {a['mm']:.0f} mm {AXIS_WORDS[a['axis']]} but {vb} for {b['mm']:.0f} mm "
                            f"{AXIS_WORDS[b['axis']]}: the views disagree, so at least one camera is off here")
        return None
    (v,) = pv
    pid = pv[v]['clusters'][0]['part_id']
    for other, r in results.items():
        if other == v:
            continue
        n, b = r['part_stats'].get(pid, [0, 0])
        if n >= 10 and b/n < .35:
            return (f"only {v} disagrees: in {other} {n-b} of {n} samples of this part's edge match the photo "
                    f"({b/n:.0%} bad), so a camera or a view-specific occlusion is the likelier cause")
    return None


def evidence(item, run_dir):
    out = []
    for v, pv in item['per_view'].items():
        k = pv['clusters'][0]
        txt = f"{v}: {pv['segments']} segment(s), {pv['length_mm']:.0f} mm of edge"
        if pv.get('offset_px') is not None:
            txt += f", photo edge {pv['offset_px']:.1f} px ({pv['offset_mm']:.0f} mm) from the model's"
        if k.get('edge_type'):
            txt += f", model edge type {k['edge_type']}"
        if k.get('luma_photo') is not None:
            txt += f", photo luma {k['luma_photo']:.0f} vs render {k['luma_model']:.0f}"
        txt += f"; image centre px {k['centroid_px']}, box {[round(x) for x in k['bbox']]}"
        out.append(txt)
    return out


def make_batches(items, results, cfg, args, out, run_dir_rel):
    geo, cams = [], []
    for it in items:
        why = camera_suspect(it, results, args)
        it['camera_suspect'] = why
        it['category'] = category(it, cfg)
        if why and it['severity'] >= args.batch_min/5:  # camera items are listed further down than batches go
            cams.append(it)
        elif not why and it['severity'] >= args.batch_min:
            geo.append(it)
    by_cat = {}
    for it in geo:
        by_cat.setdefault(it['category'], []).append(it)
    batches = []
    for cat, its in by_cat.items():
        its.sort(key=lambda i: -i['severity'])
        n = max(1, math.ceil(len(its)/5))
        size = math.ceil(len(its)/n)
        for i in range(0, len(its), size):
            batches.append({'category': cat, 'items': its[i:i+size]})
    batches.sort(key=lambda b: -sum(i['severity'] for i in b['items']))
    folder = out/'batches'
    folder.mkdir(parents=True, exist_ok=True)
    index = []
    for n, b in enumerate(batches, 1):
        slug = re.sub(r'[^a-z0-9]+', '-', b['category'].lower()).strip('-')
        name = f'{n:02d}-{slug}'
        its = b['items']
        accept = max(args.batch_min, .5*min(i['severity'] for i in its))
        region = [np.round(np.array(i['world_m'])*1000).astype(int).tolist() for i in its]
        lines = [f"# Fix batch {n:02d}: {b['category']} ({len(its)} items)", '',
                 f"From the edge-walk audit `{run_dir_rel}` (GLB sha256 {args.glb_sha}). Fix these in one pass in "
                 f"`{cfg.get('source', 'the scene script')}`, build, render the comparisons (`spot_render.py`), then re-audit:", '',
                 f"    uv run scripts/edge_audit/audit.py {args.model} --since {run_dir_rel} --batch {n:02d}", '',
                 f"**Acceptance:** items {', '.join(i['id'] for i in its)} are gone (fixed) on re-audit, and no new item "
                 f"of severity >= {accept:.0f} appears in '{b['category']}' or within 8 cm of these items. "
                 "The re-audit exits 0 when both hold.", '',
                 'Coordinates are Blender model axes in mm (X right, Y back, Z up; the front faces -Y). '
                 'Offsets are measured in the image and converted with the render depth; a move is the single '
                 'axis that best explains it (others listed are also consistent).', '']
        for it in its:
            refs = source_refs(it['part'], cfg)
            mv = it.get('move') or {}
            lines += [f"## {it['id']} {it['class']}: {it['part']}", '',
                      f"- group: {it['group']} (category {it['category']})",
                      f"- source: " + '; '.join(f"`{r['where']}` `{r['code']}`" if r['code'] else f"`{r['where']}`" for r in refs),
                      f"- class: {it['class']}; severity {it['severity']:.0f}; confidence {it['confidence']:.2f}",
                      f"- offset: " + (f"{it['offset_mm']:.0f} mm ({it['offset_px']:.1f} px)" if it.get('offset_mm') is not None
                                       else f"none measurable (no counterpart within +-{it['radius_mm']:.0f} mm)")
                      + (f"; move about {mv['mm']:.0f} mm {AXIS_WORDS.get(mv['axis'], mv['axis'])}" if mv.get('axis') else ''),
                      f"- at: x {it['world_m'][0]*1000:+.0f}, y {it['world_m'][1]*1000:+.0f}, z {it['world_m'][2]*1000:+.0f} mm",
                      f"- views: {', '.join(it['views'])}",
                      f"- crop: `{run_dir_rel}/{it['crop']}`" if it.get('crop') else '- crop: (none; raise --crops)',
                      '- photo evidence:'] + [f"  - {e}" for e in evidence(it, run_dir_rel)] + ['', it['description'], '']
        (folder/f'{name}.md').write_text('\n'.join(lines))
        index.append({'batch': f'{n:02d}', 'file': f'batches/{name}.md', 'category': b['category'],
                      'items': [i['id'] for i in its], 'keys': [i['key'] for i in its],
                      'severity': round(sum(i['severity'] for i in its), 1), 'accept_new_below': round(accept, 1),
                      'region_mm': region, 'top_item': f"{its[0]['id']} {its[0]['class']} {its[0]['part']}"})
    (out/'batches.json').write_text(json.dumps(clean({'audit': run_dir_rel, 'glb_sha256_12': args.glb_sha,
                                                'batch_min_severity': args.batch_min, 'batches': index}), indent=1))
    lines = ['# Camera items (not geometry)', '',
             'These disagreements point at a camera, not the model: re-solve the camera with the landmark fit '
             '(docs/refinement.md, "Measuring against photos") rather than editing parts.', '', '## Alignment', '']
    for v, r in results.items():
        a = r['alignment']
        lines.append(f"- {v}: residual global misalignment {a['initial']['rms_px']:.1f} px rms (shift {a['initial']['tx']:+.1f}, "
                     f"{a['initial']['ty']:+.1f} px, rot {a['initial']['rot_deg']:+.2f} deg, scale {a['initial']['scale']:.4f}); "
                     + ('camera locked (not refined)' + (f"; WARNING: {a['warning']}" if a.get('warning') else '') if a.get('locked') else
                        f"compensated: {a['compensated'] or 'no'}; camera re-solve flagged: {'yes' if a['camera_resolve'] else 'no'}"))
        if a.get('camera_refine'):
            e = a['camera_refine']['exact']
            lines.append(f"  refined camera: `{json.dumps({k: (np.round(x, 5).tolist() if isinstance(x, list) else round(x, 4)) for k, x in e.items()})}`")
    lines += ['', '## Items', '']
    for it in sorted(cams, key=lambda i: -i['severity']):
        lines += [f"- {it['id']} {it['class']} {it['part']} ({', '.join(it['views'])}; severity {it['severity']:.0f}): "
                  f"{it['camera_suspect']}" + (f" Crop `{run_dir_rel}/{it['crop']}`." if it.get('crop') else '')]
    (out/'cameras.md').write_text('\n'.join(lines)+'\n')
    return index, cams


CLASS_COMPAT = {frozenset(p) for p in (('offset', 'angle'), ('offset', 'corner'), ('angle', 'corner'),
                                       ('offset', 'extra'), ('offset', 'missing'), ('angle', 'extra'), ('angle', 'missing'))}


def class_compatible(a, b):
    """Same class, or classes one edge can move between as it gets better or
    worse: an offset beyond the search radius reads as extra + missing; an
    offset along a rotated edge as an angle; a corner sits on offsets. An extra
    (model edge, no photo edge) and a missing (photo edge, no model edge) are
    different edges."""
    return a == b or frozenset((a, b)) in CLASS_COMPAT


def part_names(part):
    return {re.sub(r'\.\d+$', '', n.strip()) for n in (part or '').split(' or ') if n.strip()}


class Geo:
    """Image and 3D geometry of items, per view, for matching between runs.
    `reproject`: {view: Camera} for views whose camera differs between the
    runs: the previous run's model-side points are re-projected from their 3D
    points (photo-side points stay: they are photo pixels)."""

    def __init__(self, reproject=None):
        self.reproject = reproject or {}
        self.cache = {}

    def segs(self, item, view, other_run=False):
        key = (id(item), view, other_run)
        if key in self.cache:
            return self.cache[key]
        out = []
        for k in _segments(item, view):
            g = k.get('geom')
            n = np.asarray(k.get('normal') or (g or {}).get('normal') or [0, 0], float)
            corner = k.get('class') == 'corner' or bool((g or {}).get('corner'))
            if g:
                mp = np.asarray(g.get('mpts', []), float).reshape(-1, 2)
                wp = np.asarray(g.get('wpts', []), float).reshape(-1, 3)
                if other_run and view in self.reproject and g.get('wpts_side') == 'model' and len(wp):
                    mp = self.reproject[view].project(wp)
                pts = np.vstack([mp, np.asarray(g.get('ppts', []), float).reshape(-1, 2)])
                bbox = np.r_[pts.min(0), pts.max(0)] if len(pts) else np.asarray(k['bbox'], float)
            else:  # a backlog written before segments carried their geometry: box and centre only
                pts, wp = None, (np.asarray([k['world_m']], float) if k.get('world_m') else None)
                bbox = np.asarray(k['bbox'], float)
                if other_run and view in self.reproject and k.get('world_m') and k.get('dir') == 'model':
                    d = self.reproject[view].project(np.asarray(k['world_m']))[0]-np.asarray(k['centroid_px'])
                    bbox = bbox+np.r_[d, d]
            model_side = bool(g and g.get('wpts_side') == 'model')
            out.append({'pts': pts, 'wpts': wp, 'bbox': bbox, 'n': n, 'corner': corner, 'model_side': model_side})
        self.cache[key] = out
        return out

    @staticmethod
    def box_gap(a, b):
        return math.hypot(max(0, a[0]-b[2], b[0]-a[2]), max(0, a[1]-b[3], b[1]-a[3]))

    def seg_dist(self, a, b, px, oriented=True):
        """(image px, 3D m) of two segments, or None if they are not at the same
        place with a compatible orientation."""
        if self.box_gap(a['bbox'], b['bbox']) > px:
            return None
        if oriented and not (a['corner'] or b['corner']) and np.any(a['n']) and np.any(b['n']):
            if angdiff(math.atan2(a['n'][1], a['n'][0]), math.atan2(b['n'][1], b['n'][0])) > math.radians(35):
                return None
        if a['pts'] is not None and b['pts'] is not None and len(a['pts']) and len(b['pts']):
            di = float(np.min(np.hypot(*(a['pts'][:, None, :]-b['pts'][None, :, :]).transpose(2, 0, 1))))
            if di > px:
                return None
        else:
            di = self.box_gap(a['bbox'], b['bbox'])
        d3 = 0.0
        if a['wpts'] is not None and b['wpts'] is not None and len(a['wpts']) and len(b['wpts']):
            d3 = float(np.min(np.linalg.norm(a['wpts'][:, None, :]-b['wpts'][None, :, :], axis=2)))
        return di, d3

    def moved_dist(self, a, b, px=24, mm=.025):
        """Second tier, for a model edge that a fix moved: both segments are model
        edges whose 3D points lie within mm (a part moved by up to mm), and
        within px (the walk's search radius) in the image. Returns the 3D distance or None."""
        if not (a['model_side'] and b['model_side']) or a['wpts'] is None or b['wpts'] is None:
            return None
        if self.box_gap(a['bbox'], b['bbox']) > px:
            return None
        if not (a['corner'] or b['corner']) and np.any(a['n']) and np.any(b['n']):
            if angdiff(math.atan2(a['n'][1], a['n'][0]), math.atan2(b['n'][1], b['n'][0])) > math.radians(35):
                return None
        d3 = float(np.min(np.linalg.norm(a['wpts'][:, None, :]-b['wpts'][None, :, :], axis=2)))
        return d3 if d3 <= mm else None

    def item_moved(self, p, c):
        best = None
        for v in set(p['per_view']) & set(c['per_view']):
            for a in self.segs(p, v, True):
                for b in self.segs(c, v):
                    r = self.moved_dist(a, b)
                    if r is not None and (best is None or r < best):
                        best = r
        return best

    def item_dist(self, p, c, px, mm, oriented=True):
        """Best (image px, 3D m) over the views both items are seen in, or None."""
        best = None
        for v in set(p['per_view']) & set(c['per_view']):
            for a in self.segs(p, v, True):
                for b in self.segs(c, v):
                    r = self.seg_dist(a, b, px, oriented)
                    if r and r[1] <= mm and (best is None or r[0]/px+r[1]/mm < best[0]/px+best[1]/mm):
                        best = r
        return best


def match_items(prev, cur, geo, px=8, mm=.05):
    """Pair each previous item with the current item at the same place: in a
    view both are seen in, a segment of each within `px` in the image (model
    side, or the photo edge an offset is measured against), at 3D points within
    `mm` (render depth), with a compatible class and orientation. Part names
    only break ties, so a fix that renames, splits or welds parts does not turn
    existing edges into new items. Second tier, for an edge the fix moved:
    model edges of the same class whose 3D points are within 2.5 cm and image
    within the 24 px search radius. Several previous items may pair with one
    current item (welded parts merge items)."""
    pairs = {}
    for p in prev:
        best = None
        for c in cur:
            if not class_compatible(p['class'], c['class']):
                continue
            r = geo.item_dist(p, c, px, mm)
            if r is not None:
                score = r[0]/px+r[1]/mm
            elif p['class'] == c['class'] and (m := geo.item_moved(p, c)) is not None:
                score = 2+m/.025  # a model edge the fix moved (second tier)
            else:
                continue
            score += (0 if part_names(p['part']) & part_names(c['part']) else .5)+(0 if p['class'] == c['class'] else .25)
            if best is None or score < best[0]:
                best = (score, c)
        if best:
            pairs[p['id']] = best[1]
    return pairs


def occupant(p, cur, geo, px=8):
    """A current item of any class and orientation at p's image place (within px
    in a shared view), or None. Called with the new items only."""
    best = None
    for c in cur:
        r = geo.item_dist(p, c, px, 1e9, oriented=False)
        if r and (best is None or r[0] < best[0]):
            best = (r[0], c)
    return best[1] if best else None


def _cam_differs(a, b):
    if not a or not b:
        return True
    return any(abs(x-y) > 1e-4 for k in ('position', 'target', 'up') for x, y in zip(a[k], b[k])) or \
        abs(a['fov_vertical_deg']-b['fov_vertical_deg']) > 1e-3 or any(abs(x-y) > 1e-5 for x, y in zip(a['shift'], b['shift']))


def reaudit(since, batch, items, dropped, results, out, model_id, args):
    """Compare this run with a previous one by geometry (match_items). Status
    of each previous item: fixed (nothing compatible at its place; for a part
    the build no longer has, nothing of any class there either), improved
    (severity at least halved), open, or suppressed (a suppress rule covers it
    or its counterpart now). New: current items at no previous item's place,
    of at least the acceptance severity (with --batch: in the batch's category
    or within 8 cm of its items)."""
    since = Path(since) if Path(since).is_absolute() else ROOT/since
    prev = json.loads((since/'backlog.json').read_text())
    prev_items = prev['items']
    region = None
    accept = args.batch_min
    cat = None
    if batch:
        bi = json.loads((since/'batches.json').read_text())
        b = next((x for x in bi['batches'] if x['batch'] == f'{int(batch):02d}'), None)
        if not b:
            raise SystemExit(f'no batch {batch} in {since}/batches.json')
        keep = set(b['items'])
        prev_items = [p for p in prev_items if p['id'] in keep]
        region, accept, cat = np.array(b['region_mm'])/1000, b['accept_new_below'], b['category']
    rules = load_suppress(model_id)
    reproject, cam_note = {}, {}
    for v, r in results.items():
        before = prev.get('views', {}).get(v, {}).get('alignment', {}).get('camera_used')
        now = r['alignment']['camera_used']
        if _cam_differs(before, now):
            reproject[v] = r['ctx']['cam']
            cam_note[v] = 'differs (previous model-side points re-projected from 3D)'
        else:
            cam_note[v] = 'same'
    geo = Geo(reproject)
    present = set()
    for r in results.values():
        for pp in r['ctx']['parts'].values():
            present |= part_names(pp.get('part'))
    pairs = match_items(prev_items, items+dropped, geo)
    # current items at the place of any previous item (the whole previous backlog) are not new
    known_now = {c['id'] for c in (match_items(prev['items'], items, geo) if batch else pairs).values()}
    fresh = [c for c in items if c['id'] not in known_now]
    rows = []
    for p in prev_items:
        c = pairs.get(p['id'])
        note = ''
        why = suppressed(p, rules)
        if why or (c is not None and c.get('suppressed')):
            status, note = 'suppressed', (why or c['suppressed'])
        elif c is None:
            status = 'fixed'
            if not part_names(p['part']) & present:  # the part is gone: fixed only if no new item took its place
                o = occupant(p, fresh, geo)
                if o is not None:
                    status, c, note = 'open', o, 'part removed, but a new item is at its place'
        elif c['severity'] < .5*p['severity']:
            status = 'improved'
        else:
            status = 'open'
        if c is not None and c['part'] != p['part'] and not note:
            note = f"matched by place (now {c['part']})"
        rows.append({'prev': p['id'], 'class': p['class'], 'part': p['part'], 'prev_severity': p['severity'], 'status': status,
                     'now': c['id'] if c else None, 'now_class': c['class'] if c else None,
                     'now_severity': c['severity'] if c else None, 'note': note[:160]})
    known_now |= {r['now'] for r in rows if r['now']}
    new = []
    for c in items:
        if c['id'] in known_now or c['severity'] < accept:
            continue
        if region is not None:
            near = np.min(np.linalg.norm(region-np.array(c['world_m']), axis=1)) < .08
            if not (near or c.get('category') == cat):
                continue
        new.append({'now': c['id'], 'class': c['class'], 'part': c['part'], 'severity': c['severity'], 'views': c['views']})
    counts = {k: sum(r['status'] == k for r in rows) for k in ('fixed', 'improved', 'open', 'suppressed')}
    # a batch passes when each of its items is gone (or suppressed), or at least
    # halved and below the acceptance severity, and nothing new of that size appeared
    passed = not new and all(r['status'] in ('fixed', 'suppressed') or (r['status'] == 'improved' and r['now_severity'] < accept) for r in rows)
    res = {'since': str(since.relative_to(ROOT)) if str(since).startswith(str(ROOT)) else str(since),
           'since_glb': prev.get('glb_sha256_12'), 'now_glb': args.glb_sha, 'batch': batch, 'accept_new_below': accept,
           'matching': 'geometric: image 8 px, 3D 5 cm, compatible class and orientation; part names break ties',
           'cameras': cam_note, 'counts': counts, 'new': new, 'passed': passed if batch else None, 'items': rows}
    (out/'reaudit.json').write_text(json.dumps(clean(res), indent=1))
    lines = [f"# Re-audit {model_id}: {res['since_glb']} -> {res['now_glb']}" + (f", batch {int(batch):02d}" if batch else ''), '',
             f"Against `{res['since']}`. Fixed {counts['fixed']}, improved {counts['improved']}, still open {counts['open']}, "
             f"suppressed {counts['suppressed']}; {len(new)} new item(s) of severity >= {accept:.0f}" + (' in the batch region' if batch else '') + '.'
             + (f" **{'PASS' if passed else 'FAIL'}**" if batch else ''), '',
             'Items are matched by place (image and 3D), not by part name. Cameras vs the previous run: '
             + ', '.join(f'{v} {n}' for v, n in cam_note.items()) + '.', '',
             '| previous | class | part | severity | status | now | note |', '|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"| {r['prev']} | {r['class']} | {r['part']} | {r['prev_severity']:.0f} | {r['status']} | "
                     f"{(r['now'] + ' ' + r['now_class'] + ' ' + format(r['now_severity'], '.0f')) if r['now'] else '-'} | {r['note']} |")
    if new:
        lines += ['', '## New', ''] + [f"- {n['now']} {n['class']} {n['part']} ({', '.join(n['views'])}; severity {n['severity']:.0f})" for n in new]
    (out/'reaudit.md').write_text('\n'.join(lines)+'\n')
    print(f"re-audit vs {res['since']}: fixed {counts['fixed']}, improved {counts['improved']}, open {counts['open']}, "
          f"suppressed {counts['suppressed']}, new {len(new)}" + (f" -> {'PASS' if passed else 'FAIL'}" if batch else ''))
    return res


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model')
    ap.add_argument('views', nargs='*')
    ap.add_argument('--glb', help='default: spot/web/data/<model>/<stem>.glb, else work/<stem>/out/<stem>.glb')
    ap.add_argument('--radius', type=int, default=24, help='search radius along the normal, px')
    ap.add_argument('--tol', type=float, default=3.0, help='offsets within this many px are a match')
    ap.add_argument('--step', type=int, default=4, help='sample spacing along contours, px')
    ap.add_argument('--max-angle', type=float, default=20, help='orientation tolerance, degrees')
    ap.add_argument('--align-max', type=float, default=3.0, help='compensate a global misalignment above this rms, px')
    ap.add_argument('--no-compensate', action='store_true', help='measure the misalignment but walk the camera as given')
    ap.add_argument('--cameras', help='JSON {view: exact camera} used instead of the comparison cameras (locked unless --refine-camera)')
    lk = ap.add_mutually_exclusive_group()
    lk.add_argument('--locked-camera', dest='locked_camera', action='store_true', default=None,
                    help="use the comparison's camera as is, never refine it (default when it has an exact camera); "
                         'the residual similarity is reported and warned about above --align-max')
    lk.add_argument('--refine-camera', dest='locked_camera', action='store_false',
                    help='refine the camera against the photo edges when misaligned (the old behaviour)')
    ap.add_argument('--canny-lo', type=float, default=30)
    ap.add_argument('--canny-hi', type=float, default=80)
    ap.add_argument('--sigma', type=float, default=1.4)
    ap.add_argument('--min-len', type=int, default=12, help='shortest model contour, px')
    ap.add_argument('--min-len-photo', type=int, default=30, help='shortest photo contour, px')
    ap.add_argument('--min-run', type=int, default=4, help='fewest consecutive offset samples for a segment')
    ap.add_argument('--min-run-unmatched', type=int, default=6, help='fewest consecutive unmatched samples for a segment')
    ap.add_argument('--device', default='METAL')
    ap.add_argument('--no-cache', action='store_true', help='re-render even when work/audit/<model>/cache has this GLB and camera')
    ap.add_argument('--crops', type=int, default=60, help='write crops for the top N items')
    ap.add_argument('--out')
    ap.add_argument('--batch-min', type=float, default=1500, help='items below this severity are not batched')
    ap.add_argument('--since', help='a previous audit folder: report its items as fixed / improved / open, and new items')
    ap.add_argument('--batch', help='with --since: only that batch; exit 1 unless its items are fixed and nothing new appeared')
    a = ap.parse_args()
    t0 = time.time()
    spec = json.loads((ROOT/'spot/comparisons.json').read_text())
    model = next((m for m in spec['models'] if m['id'] == a.model), None)
    if not model:
        raise SystemExit(f"no model {a.model} in spot/comparisons.json")
    glb = Path(a.glb) if a.glb else next(p for p in (DATA/model['id']/f"{model.get('stem', model['id'])}.glb",
                                                    ROOT/'work'/model.get('stem', '')/'out'/f"{model.get('stem', '')}.glb",
                                                    ROOT/model.get('glb', '')) if p.is_file())
    glb_sha = sha12(glb)
    cfg = load_config(model['id'])
    views = [c for c in model['comparisons'] if not a.views or c['id'] in a.views]
    views += [c for c in cfg.get('extra_views', []) if not a.views or c['id'] in a.views]
    out = Path(a.out) if a.out else ROOT/'work/audit'/model['id']/datetime.now().strftime('%Y%m%d-%H%M')
    out.mkdir(parents=True, exist_ok=True)
    cache = ROOT/'work/audit'/model['id']/'cache'
    print(f"edge audit {model['id']}: {glb.relative_to(ROOT) if str(glb).startswith(str(ROOT)) else glb} sha256 {glb_sha}, views {[c['id'] for c in views]}")
    results = {}
    for c in views:
        results[c['id']] = analyse_view(model, c, cfg, a, glb, cache, out)
    items = build_items(results, a, model['id'], glb_sha, cfg)
    rules = load_suppress(model['id'])
    kept, dropped = [], []
    for it in items:
        why = suppressed(it, rules)
        if why:
            it['suppressed'] = why
            dropped.append(it)
        else:
            kept.append(it)
    for n, it in enumerate(kept, 1):
        it['id'] = f"{model['id']}-{n:03d}"
    for it in kept[:a.crops]:
        it['crop'], it['crop_box'], it['crop_view'] = item_crop(it, results, out)
    for it in kept[a.crops:]:
        it['crop'] = ''
    a.model, a.glb_sha = model['id'], glb_sha
    run_rel = str(out.relative_to(ROOT)) if str(out).startswith(str(ROOT)) else str(out)
    batches, cam_items = make_batches(kept, results, cfg, a, out, run_rel)
    hot = build_hotspots(kept, results, model['id'])
    for h in hot[:20]:
        h['crop'], h['crop_view'] = hotspot_crop(h, results, out)
    items_overview(kept, results, out)
    t_total = time.time()-t0
    write_reports(out, model, glb, glb_sha, results, kept, dropped, a, t_total, hot)
    print(f"{len(batches)} batches ({sum(len(b['items']) for b in batches)} items), {len(cam_items)} camera items -> batches/, cameras.md")
    for b in batches:
        print(f"  {b['batch']} {b['category']:14s} {len(b['items'])} items, sev {b['severity']:.0f}; top {b['top_item']}")
    if a.since:
        res = reaudit(a.since, a.batch, kept, dropped, results, out, model['id'], a)
        if a.batch and not res['passed']:
            sys.exit(1)
    print('hotspots:')
    for h in hot[:8]:
        print(f"  {h['id']} sev {h['severity']:.0f} {h['group']}: {len(h['items'])} items, {', '.join(h['parts'][:4])}")
    print(f"{len(kept)} items ({len(dropped)} suppressed) in {t_total:.0f} s -> {out.relative_to(ROOT) if str(out).startswith(str(ROOT)) else out}")
    for it in kept[:15]:
        mm = f"{it['offset_mm']:.0f} mm" if it.get('offset_mm') is not None else f"{it['length_mm']:.0f} mm long"
        print(f"  {it['id']} {it['class']:8s} {it['part'][:44]:44s} {mm:>12s} {','.join(it['views']):12s} sev {it['severity']:.0f}")


if __name__ == '__main__':
    main()
