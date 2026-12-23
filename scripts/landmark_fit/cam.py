"""Pinhole camera in Blender convention (Z up), matching spot_render / viewer.js."""
import numpy as np
W, H = 1400, 1050

def basis(pos, target, up):
    f = np.asarray(target, float) - pos; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, f

def project(P, pos, target, up, fov_deg, shift, k1=0.0):
    pos = np.asarray(pos, float); r, u, f = basis(pos, target, up)
    d = np.asarray(P, float) - pos
    x, y, z = d @ r, d @ u, d @ f
    fp = (H / 2) / np.tan(np.radians(fov_deg) / 2)
    xn, yn = x / z, y / z
    s = 1 + k1 * (xn * xn + yn * yn)
    L = max(W, H)
    return np.stack([W / 2 + fp * xn * s - shift[0] * L, H / 2 - fp * yn * s + shift[1] * L], -1)
