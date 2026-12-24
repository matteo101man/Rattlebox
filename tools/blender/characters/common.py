"""Shared math, noise and mesh-part helpers. Blender space: +X = character left, -Y = forward, +Z = up."""
import math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

V = Vector
UP = Vector((0, 0, 1))
FWD = Vector((0, -1, 0))
LEFT = Vector((1, 0, 0))


def rfu(r, f, u):
    """Authoring coordinates (right, forward, up) -> Blender."""
    return Vector((-r, -f, u))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, x):
    t = clamp((x - a) / (b - a)) if b != a else float(x >= a)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def table(tbl, x):
    """Piecewise Catmull-Rom lookup. tbl = [(x, a, b, ...)] ascending x; returns list."""
    n = len(tbl)
    if x <= tbl[0][0]:
        return list(tbl[0][1:])
    if x >= tbl[-1][0]:
        return list(tbl[-1][1:])
    i = 0
    while tbl[i + 1][0] < x:
        i += 1
    x0, x1 = tbl[i][0], tbl[i + 1][0]
    h = x1 - x0
    t = (x - x0) / h
    out = []
    for k in range(1, len(tbl[0])):
        p0, p1 = tbl[i][k], tbl[i + 1][k]
        m0 = (p1 - tbl[i - 1][k]) / (x1 - tbl[i - 1][0]) if i > 0 else (p1 - p0) / h
        m1 = (tbl[i + 2][k] - p0) / (tbl[i + 2][0] - x0) if i + 2 < n else (p1 - p0) / h
        t2, t3 = t * t, t * t * t
        out.append((2 * t3 - 3 * t2 + 1) * p0 + (t3 - 2 * t2 + t) * h * m0
                   + (-2 * t3 + 3 * t2) * p1 + (t3 - t2) * h * m1)
    return out


def norm_weights(w, maxn=4):
    items = sorted(((k, v) for k, v in w.items() if v > 1e-4), key=lambda kv: -kv[1])[:maxn]
    s = sum(v for _, v in items)
    return {k: v / s for k, v in items}


def mix_w(a, b, t):
    """Blend two weight dicts."""
    out = {}
    for k, v in a.items():
        out[k] = out.get(k, 0) + v * (1 - t)
    for k, v in b.items():
        out[k] = out.get(k, 0) + v * t
    return out


class Part:
    """A mesh chunk with its own UV rectangle and paint function."""

    def __init__(self, name, mat, paint, density=1.0):
        self.name, self.mat, self.paint, self.density = name, mat, paint, density
        self.verts, self.attrs, self.weights, self.faces, self.uvs = [], [], [], [], []
        self.islands = []   # (first face, end face, (metres u, metres v))

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)


def loft(part, rings, weight_fn, closed=True, flip=None):
    """rings: list of lists of points with equal count. weight_fn(point, ring_i, col_j) -> dict.
    u runs across a ring, v along the ring list. attrs are (metres across, metres along)."""
    n = len(rings[0])
    m = len(rings)
    cols = n + 1 if closed else n
    lens = [0.0]
    cents = [sum((V(p) for p in r), V((0, 0, 0))) / n for r in rings]
    circ = []
    for i, r in enumerate(rings):
        c = 0.0
        for j in range(cols - 1):
            c += (V(r[(j + 1) % n]) - V(r[j % n])).length
        circ.append(c)
        if i:
            step = sum((V(rings[i][j]) - V(rings[i - 1][j])).length for j in range(n)) / n
            lens.append(lens[-1] + step)
    maxc = max(circ) or 1e-3
    total = lens[-1] or 1e-3
    base = len(part.verts)
    for i, r in enumerate(rings):
        for j in range(n):
            p = V(r[j])
            part.verts.append(p)
            part.attrs.append((j / (cols - 1) * maxc, lens[i]))
            part.weights.append(norm_weights(weight_fn(p, i, j)))
    faces, uvs = [], []
    for i in range(m - 1):
        for j in range(cols - 1):
            a, b = base + i * n + j, base + i * n + (j + 1) % n
            c, d = base + (i + 1) * n + (j + 1) % n, base + (i + 1) * n + j
            u0, u1 = j / (cols - 1), (j + 1) / (cols - 1)
            v0, v1 = lens[i] / total, lens[i + 1] / total
            faces.append([a, b, c, d])
            uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    if flip is None:
        # orient outward: compare face normals with the direction from ring centres
        score = 0.0
        for k, f in enumerate(faces):
            p = [part.verts[x] for x in f]
            nrm = (p[2] - p[0]).cross(p[3] - p[1])
            i = k // (cols - 1)
            mid = (p[0] + p[1] + p[2] + p[3]) / 4
            score += nrm.dot(mid - (cents[i] + cents[i + 1]) / 2)
        flip = score < 0
    if flip:
        faces = [f[::-1] for f in faces]
        uvs = [u[::-1] for u in uvs]
    part.islands.append((len(part.faces), len(part.faces) + len(faces), (maxc, total)))
    part.faces += faces
    part.uvs += uvs
    return part


def frame(axis, hint):
    """Orthonormal (side, front) pair perpendicular to axis, front closest to hint."""
    a = V(axis).normalized()
    f = V(hint) - a * V(hint).dot(a)
    if f.length < 1e-6:
        f = a.orthogonal()
    f.normalize()
    s = a.cross(f).normalized()
    return s, f


def tube_rings(path, radii, n, hint=FWD, squash=1.0, mod=None):
    """Rings around a polyline. radii: per point float or (side, front)."""
    rings = []
    for i, p in enumerate(path):
        p = V(p)
        if i == 0:
            ax = V(path[1]) - p
        elif i == len(path) - 1:
            ax = p - V(path[i - 1])
        else:
            ax = V(path[i + 1]) - V(path[i - 1])
        s, f = frame(ax, hint)
        r = radii[i]
        rs, rf = (r, r * squash) if not isinstance(r, (tuple, list)) else r
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            k = mod(i, a) if mod else 1.0
            ring.append(p + s * (math.sin(a) * rs * k) + f * (math.cos(a) * rf * k))
        rings.append(ring)
    return rings


def resample(pts, n):
    """Catmull-Rom resample of a polyline to n points."""
    pts = [V(p) for p in pts]
    out = []
    m = len(pts) - 1
    for i in range(n):
        x = i / (n - 1) * m
        k = min(int(x), m - 1)
        t = x - k
        p0, p1, p2, p3 = pts[max(k - 1, 0)], pts[k], pts[k + 1], pts[min(k + 2, m)]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    return out


# ---------------- numpy noise ----------------
def _hash(ix, iy, iz):
    h = (ix * 374761393 + iy * 668265263 + iz * 1274126177) & 0x7fffffff
    h = ((h ^ (h >> 13)) * 1103515245) & 0x7fffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def noise(x, y, z=None):
    """Value noise in [0,1] for numpy arrays."""
    if z is None:
        z = np.zeros_like(x)
    xi, yi, zi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = x - xi, y - yi, z - zi
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    def l(a, b, t):
        return a + (b - a) * t
    c00 = l(_hash(xi, yi, zi), _hash(xi + 1, yi, zi), fx)
    c10 = l(_hash(xi, yi + 1, zi), _hash(xi + 1, yi + 1, zi), fx)
    c01 = l(_hash(xi, yi, zi + 1), _hash(xi + 1, yi, zi + 1), fx)
    c11 = l(_hash(xi, yi + 1, zi + 1), _hash(xi + 1, yi + 1, zi + 1), fx)
    return l(l(c00, c10, fy), l(c01, c11, fy), fz)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
