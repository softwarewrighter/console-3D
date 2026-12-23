"""Generic photo fit of a parametric Bob-Pipe model: bob builds the parts, each photo's solved
camera projects them into a z-buffered id map (with static occluders), and the score is a
two-sided chamfer between the model's edges and the photo's Canny edges, in pixels."""
import json, subprocess, tempfile, os, re, numpy as np, cv2

def read_pipe_defaults(pipe):
    """Top-level NAME = number lines of a pipe: its parameters and their defaults."""
    out = {}
    for line in open(pipe):
        m = re.match(r'^([A-Z][A-Z0-9_]*)\s*=\s*(-?[0-9.]+)\s*(#.*)?$', line.strip())
        if m: out[m.group(1)] = float(m.group(2))
    return out

def build(pipe, params, offset=(0, 0, 0)):
    """Run bob; return {part: [polygon vertex arrays (world)]}."""
    fd, obj = tempfile.mkstemp(suffix='.obj'); os.close(fd)
    sets = sum((['--set', f'{k}={v:.6f}'] for k, v in params.items()), [])
    r = subprocess.run(['bob', 'eval', '-q', '--scene', '--out', obj, *sets, pipe], capture_output=True, text=True)
    if r.returncode: os.unlink(obj); raise RuntimeError(r.stderr[-400:])
    verts, parts, name = [], {}, None
    for line in open(obj):
        if line.startswith('o '): name = line.split()[1]; parts[name] = []
        elif line.startswith('v '): verts.append([float(t) for t in line.split()[1:4]])
        elif line.startswith('f '): parts[name].append([int(t.split('/')[0]) - 1 for t in line.split()[1:]])
    os.unlink(obj)
    V = np.array(verts) + np.array(offset)
    return {n: [V[f] for f in fs] for n, fs in parts.items()}

class Camera:
    def __init__(self, c, size):
        self.W, self.H = size; self.pos = np.array(c['position'], float)
        f = np.array(c['target'], float) - self.pos; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, c['up']); self.r = r / np.linalg.norm(r); self.u = np.cross(self.r, self.f)
        self.fp = (self.H / 2) / np.tan(np.radians(c['fov_vertical_deg']) / 2)
        L = max(self.W, self.H); self.sx, self.sy = c['shift'][0] * L, c['shift'][1] * L
    def project(self, P):
        d = P - self.pos; z = d @ self.f
        return np.stack([self.W / 2 + self.fp * (d @ self.r) / z - self.sx, self.H / 2 - self.fp * (d @ self.u) / z + self.sy], -1), z

def raster(polys, cam, roi, ids, zinv, idmap, scale=1.0):
    """Z-buffer polygons into idmap/zinv (ROI pixels, in place). ids: one id per polygon."""
    x0, y0, x1, y1 = roi; Hh, Ww = idmap.shape
    for P, pid in zip(polys, ids):
        uv, z = cam.project(P)
        if (z <= 0).any(): continue
        uv = (uv - (x0, y0)) * scale
        bx0, by0 = np.floor(uv.min(0)).astype(int); bx1, by1 = np.ceil(uv.max(0)).astype(int) + 1
        bx0, by0 = max(bx0, 0), max(by0, 0); bx1, by1 = min(bx1, Ww), min(by1, Hh)
        if bx0 >= bx1 or by0 >= by1: continue
        m = np.zeros((by1 - by0, bx1 - bx0), np.uint8)
        cv2.fillPoly(m, [np.round((uv - (bx0, by0)) * 16).astype(np.int32)], 1, shift=4)
        if not m.any(): continue
        # 1/z is affine in screen coordinates: fit it from the polygon's vertices
        A = np.c_[uv, np.ones(len(uv))]; coef = np.linalg.lstsq(A, 1 / z, rcond=None)[0]
        yy, xx = np.nonzero(m); zi = coef[0] * (xx + bx0) + coef[1] * (yy + by0) + coef[2]
        sub = zinv[by0:by1, bx0:bx1]; better = zi > sub[yy, xx]
        sub[yy[better], xx[better]] = zi[better]; idmap[by0:by1, bx0:bx1][yy[better], xx[better]] = pid

def normal_bucket(P):
    n = np.cross(P[1] - P[0], P[2] - P[0]); n /= (np.linalg.norm(n) or 1)
    return tuple(np.round(n * 6).astype(int))

class View:
    """One photo: camera, ROI, Canny edges and distance map, static occluder z-buffer."""
    def __init__(self, name, photo, cam_json, roi, occluders=(), scale=1.0, canny=(30, 90), blur=5):
        im = cv2.imread(photo, cv2.IMREAD_GRAYSCALE); self.name = name
        self.cam = Camera(cam_json, im.shape[::-1]); self.roi = roi; self.scale = scale
        x0, y0, x1, y1 = roi; crop = im[y0:y1, x0:x1]
        if scale != 1: crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        self.gray = crop
        self.edges = cv2.Canny(cv2.GaussianBlur(crop, (blur, blur), 0), *canny) > 0
        self.dt = cv2.distanceTransform((~self.edges).astype(np.uint8) * 255, cv2.DIST_L2, 3)
        self.zinv0 = np.zeros(crop.shape, float); self.id0 = np.full(crop.shape, -2, np.int32)
        for polys in occluders: raster(polys, self.cam, roi, [-1] * len(polys), self.zinv0, self.id0, scale)

    def render(self, parts, part_ids):
        """id = part index * 1000 + normal bucket index; -1 occluder, -2 background."""
        zinv, idm = self.zinv0.copy(), self.id0.copy(); buckets = {}
        for name, polys in parts.items():
            pi = part_ids[name]
            ids = [pi * 1000 + buckets.setdefault((pi, normal_bucket(P)), len(buckets)) for P in polys]
            raster(polys, self.cam, self.roi, ids, zinv, idm, self.scale)
        up = {pi * 1000 + i for (pi, nb), i in buckets.items() if abs(nb[2]) >= 3}
        return idm, up

def hide_tops(idm, up, parts):
    """Up-facing faces of the given parts become -3: covered by an unmodelled object resting on
    them (the monitor on its risers); their boundary with the visible faces still counts."""
    ids = [i for i in up if i // 1000 in parts]
    if ids: idm = idm.copy(); idm[np.isin(idm, ids)] = -3
    return idm

def edge_sets(idm, keep_above_parts=()):
    """Model edge pixels, its outer silhouette, and the 'above' region (background over the model)."""
    ei = idm >= 0; bg = idm == -2
    below = np.maximum.accumulate(ei[::-1], axis=0)[::-1]; above = bg & below
    E = np.zeros_like(ei); S = np.zeros_like(ei)
    for a, b in ((idm[:, :-1], idm[:, 1:]), (idm[:-1, :], idm[1:, :])):
        diff = (a != b) & ((a >= 0) | (b >= 0)) & (a != -1) & (b != -1)
        sil = diff & ((a == -2) | (b == -2))
        # silhouette against the masked region above the model counts only for some parts (risers)
        ab = (above[:, :-1] | above[:, 1:]) if a.shape[1] != idm.shape[1] else (above[:-1, :] | above[1:, :])
        part = np.maximum(a, b) // 1000
        drop = sil & ab & ~np.isin(part, list(keep_above_parts))
        e = diff & ~drop
        if a.shape[1] != idm.shape[1]: E[:, :-1] |= e; S[:, :-1] |= sil & ~drop
        else: E[:-1, :] |= e; S[:-1, :] |= sil & ~drop
    return E, S, above

def score_view(view, idm, up=(), keep_above_parts=(), inner_parts=None, cap=20, band=12):
    E, S, above = edge_sets(idm, keep_above_parts)
    if not E.any(): return cap, {}
    fwd = np.minimum(view.dt[E], cap).mean()
    dE = cv2.distanceTransform((~E).astype(np.uint8) * 255, cv2.DIST_L2, 3)
    dS = cv2.distanceTransform((~S).astype(np.uint8) * 255, cv2.DIST_L2, 3)
    ei = (idm >= 0).astype(np.uint8)
    ring = (cv2.dilate(ei, np.ones((2 * band + 1,) * 2, np.uint8)) > 0) & (idm == -2) & ~above
    out_edges = view.edges & ring                       # photo edges just outside the model
    inner = np.isin(idm // 1000, list(inner_parts)) & (idm >= 0) if inner_parts is not None else (idm >= 0)
    inner &= ~np.isin(idm, list(up))  # not up-facing faces: the monitor covers the deck in the photos
    inner = cv2.erode(inner.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    in_edges = view.edges & inner                        # photo edges on the model's own faces
    rev = np.concatenate([np.minimum(dS[out_edges], cap), np.minimum(dE[in_edges], cap)])
    rev = rev.mean() if len(rev) else 0
    return 0.5 * fwd + 0.5 * rev, {'fwd': fwd, 'rev': rev}

def overlay(view, idm, path, keep_above_parts=()):
    E, S, above = edge_sets(idm, keep_above_parts)
    im = cv2.cvtColor(view.gray, cv2.COLOR_GRAY2BGR)
    im[above] = (im[above] * 0.5).astype(np.uint8)
    im[view.edges] = (0, 0, 255)
    im[cv2.dilate(E.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0] = (255, 255, 0)
    cv2.imwrite(path, im)
