"""Atlas packing, vertex AO and per-texel procedural painting (painted from 3D rest positions).
Each painter returns base colour and may set g['h'] (height in metres -> normal map), g['r'] (roughness)
and g['m'] (metallic). AO goes into the occlusion channel, never into base colour."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import noise, sstep
from character import hairline
from skeleton import *

ATLAS_RES = {0: 2048, 1: 2048, 2: 1024, 3: 1024, 4: 1024, 5: 1024}   # skin, cloth, gear, hair, katana, scabbard
ATLAS_NAME = {0: 'skin', 1: 'cloth', 2: 'gear', 3: 'hair', 4: 'katana', 5: 'scabbard'}
PAD = 4


def pack(islands, res):
    """islands: list of (w_m, h_m, density). Returns pixel rects (x, y, w, h)."""
    def attempt(scale):
        sizes = [(max(6, min(res - 2 * PAD, int(w * d * scale))), max(6, min(res - 2 * PAD, int(h * d * scale))))
                 for w, h, d in islands]
        order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
        rects = [None] * len(sizes)
        shelves, top = [], 0
        for i in order:
            w, h = sizes[i][0] + 2 * PAD, sizes[i][1] + 2 * PAD
            for sh in shelves:
                if sh[1] >= h and sh[2] + w <= res:
                    break
            else:
                if top + h > res or w > res:
                    return None
                sh = [top, h, 0]
                shelves.append(sh)
                top += h
            rects[i] = (sh[2] + PAD, sh[0] + PAD, sizes[i][0], sizes[i][1])
            sh[2] += w
        return rects
    lo, hi, best = 50.0, 14000.0, None
    for _ in range(28):
        mid = (lo + hi) / 2
        r = attempt(mid)
        if r:
            lo, best = mid, r
        else:
            hi = mid
    assert best, 'atlas overflow'
    return best


def vertex_normals(part):
    nr = [Vector((0, 0, 0)) for _ in part.verts]
    for f in part.faces:
        p = [part.verts[i] for i in f]
        n = (p[2] - p[0]).cross(p[3] - p[1]) if len(f) == 4 else (p[1] - p[0]).cross(p[2] - p[0])
        for i in f:
            nr[i] += n
    return [n.normalized() if n.length > 1e-12 else Vector((0, 0, 1)) for n in nr]


def bake_ao(parts, rays=32, dist=0.14):
    verts, polys = [], []
    for part in parts:
        b = len(verts)
        verts += part.verts
        polys += [[i + b for i in f] for f in part.faces]
    bvh = BVHTree.FromPolygons(verts, polys)
    dirs = []
    for i in range(rays):
        z = 1 - (i + 0.5) / rays
        r = math.sqrt(1 - z * z)
        a = i * 2.39996
        dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    for part in parts:
        nr = vertex_normals(part)
        ao = []
        for p, n in zip(part.verts, nr):
            t = n.orthogonal().normalized()
            s = n.cross(t)
            occ = 0.0
            o = p + n * 0.004
            for d in dirs:
                hit = bvh.ray_cast(o, t * d.x + s * d.y + n * d.z, dist)
                if hit[0] is not None:
                    occ += (1 - hit[3] / dist) ** 0.5
            ao.append(max(0.0, 1 - occ / rays * 1.15))
        part.ao, part.nrm = ao, nr


def raster(part, island, rect, buf, iid):
    x0, y0, w, h = rect
    f0, f1, (mw, mh) = island
    for fi in range(f0, f1):
        f = part.faces[fi]
        uv = part.uvs[fi]
        for tri in ((0, 1, 2), (0, 2, 3))[:len(f) - 2]:
            (ax, ay), (bx, by), (cx, cy) = [(x0 + uv[k][0] * w, y0 + uv[k][1] * h) for k in tri]
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-9:
                continue
            lox = max(int(math.floor(min(ax, bx, cx) - 1)), x0 - 1, 0)
            loy = max(int(math.floor(min(ay, by, cy) - 1)), y0 - 1, 0)
            hix = min(int(math.ceil(max(ax, bx, cx) + 1)), x0 + w + 1)
            hiy = min(int(math.ceil(max(ay, by, cy) + 1)), y0 + h + 1)
            if hix <= lox or hiy <= loy:
                continue
            gx = np.arange(lox, hix) + 0.5 - cx
            gy = (np.arange(loy, hiy) + 0.5 - cy)[:, None]
            l0 = ((by - cy) * gx + (cx - bx) * gy) / d
            l1 = ((cy - ay) * gx + (ax - cx) * gy) / d
            l2 = 1 - l0 - l1
            m = (l0 >= -0.06) & (l1 >= -0.06) & (l2 >= -0.06)
            py, px = np.nonzero(m)
            if not len(py):
                continue
            L = np.stack([l0[m], l1[m], l2[m]], 1)
            px, py = px + lox, py + loy
            vid = [f[k] for k in tri]
            buf['id'][py, px] = iid
            buf['P'][py, px] = L @ np.array([part.verts[v] for v in vid])
            buf['N'][py, px] = L @ np.array([part.nrm[v] for v in vid])
            us = L @ np.array([uv[k] for k in tri])
            buf['UV'][py, px] = us
            buf['ST'][py, px] = us * np.array((mw, mh))
            buf['AO'][py, px] = L @ np.array([part.ao[v] for v in vid])


# --------------------------------------------------------------------------- paint helpers
def mix(c, col, m):
    m = np.clip(m, 0, 1)[:, None]
    return c * (1 - m) + np.array(col) * m


def fill(n, col):
    return np.tile(np.array(col, float), (n, 1))


def shade(c, k):
    return c * np.clip(k, 0, 2)[:, None]


def G(d, w):
    return np.exp(-(d / w) ** 2)


def bump(g, h, m=None):
    g['h'] = g['h'] + (h if m is None else h * m)


def rough(g, val, m=1.0):
    g['r'] = g['r'] * (1 - m) + val * m


def weave(c, g, amp=0.09, per=0.0042, depth=0.00022):
    S, T = g['S'], g['T']
    w = np.sin(S * 2 * math.pi / per) * np.sin(T * 2 * math.pi / per)
    if not g.get('woven'):
        g['woven'] = True
        bump(g, depth * (np.maximum(w, -0.4) + 0.35 * (noise(S * 420, T * 420) - 0.5) + 0.5 * (noise(S * 130, T * 700) - 0.5)))
        rough(g, 0.88)
    k = 1 + amp * w * 0.8 + (noise(S * 330, T * 330) - 0.5) * amp * 1.6 + (noise(S * 35, T * 12) - 0.5) * 0.10 + (noise(S * 8, T * 8) - 0.5) * 0.10
    return shade(c, k)


def seam(c, dist, g, col_dark=0.55, T=None):
    bump(g, -0.0007 * G(dist, 0.0028) + 0.00035 * G(np.abs(dist) - 0.0045, 0.0016))
    c = shade(c, 1 - (1 - col_dark) * G(dist, 0.0022))
    st = G(np.abs(dist) - 0.0045, 0.0012)
    if T is not None:
        st = st * (np.sin(T * 2 * math.pi / 0.009) > 0.2)
    return shade(c, 1 + 0.35 * st)


def dots_pattern(c, S, T, col, cell=0.062, r=0.0048):
    row = np.floor(T / cell)
    sx = np.mod(S + row * cell * 0.5, cell) - cell / 2
    ty = np.mod(T, cell) - cell / 2
    d = np.minimum.reduce([np.hypot(sx - ox, ty - oy) for ox, oy in ((0, r * 1.2), (-r, -r * 0.6), (r, -r * 0.6))])
    return mix(c, col, sstep(r * 0.62, r * 0.42, d) * 0.75)


def crest(c, x, z, mask, col):
    """Original emblem: ring with three rising slashes."""
    ring = G(np.hypot(x, z) - 0.033, 0.0036)
    bars = np.zeros_like(x)
    u, v = (x + z) * 0.7071, (z - x) * 0.7071
    for off in (-0.014, 0.0, 0.014):
        bars = np.maximum(bars, sstep(0.0042, 0.0028, np.abs(v - off)) * sstep(0.024, 0.021, np.abs(u - off * 0.6)))
    return mix(c, col, np.maximum(ring, bars) * mask)


def skin_base(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    c = fill(n, sp['skin'])
    c = shade(c, 1 + (noise(x * 90, y * 90, z * 90) - 0.5) * 0.11 + (noise(x * 420, y * 420, z * 420) - 0.5) * 0.09)
    old = 1.6 if sp['old'] else 1.0
    bump(g, old * (0.00013 * (noise(x * 900, y * 900, z * 900) - 0.5) + 0.00022 * (noise(x * 280, y * 280, z * 280) - 0.5)))
    rough(g, 0.50 + 0.16 * noise(x * 60, y * 60, z * 60))
    return mix(c, (0.68, 0.40, 0.31), np.clip(noise(x * 28 + 7, y * 28, z * 28) - 0.55, 0, 1) * 0.45)


# --------------------------------------------------------------------------- painters
def p_kimono(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    c = fill(n, sp['kimono'])
    if not sp['old']:
        c = dots_pattern(c, g['S'], g['T'], (0.55, 0.63, 0.72))
    c = weave(c, g)
    fold = noise(x * 75, y * 75, z * 9)
    m = sstep(1.24, 1.09, z)
    c = shade(c, 1 + (fold - 0.5) * 0.30 * m)
    bump(g, (fold - 0.5) * 0.0050 * m + (noise(x * 22, y * 22, z * 30) - 0.5) * 0.0028)
    d = np.abs(x) * 0.8 + (z - 1.22) * 0.6
    arm_m = sstep(0.09, 0.14, np.abs(x)) * sstep(1.36, 1.28, z)
    c = shade(c, 1 - 0.10 * G(np.sin(d * 120) - 1, 0.35) * arm_m)
    bump(g, -0.0018 * G(np.sin(d * 120) - 1, 0.5) * arm_m)
    c = seam(c, np.where(y > 0, np.abs(x), 1.0), g, T=z)
    c = seam(c, np.abs(y - 0.008) + (np.abs(x) < 0.09), g, T=z)
    front = y < 0.0
    vw = np.clip((z - 1.17) * 0.36, 0, 0.09)
    inner = front & (np.abs(x) < vw)
    c = np.where(inner[:, None], weave(fill(n, sp['inner']), g, 0.06), c)
    skin = front & (np.abs(x) < np.clip((z - 1.335) * 0.42, 0, 0.055))
    h0, r0 = g['h'].copy(), g['r'].copy()
    sk = skin_base(g, sp, n)
    g['h'] = np.where(skin, (noise(x * 600, y * 600, z * 600) - 0.5) * 0.0002, h0)
    g['r'] = np.where(skin, 0.55, r0)
    sk = shade(sk, 1 - 0.18 * G(x, 0.006) - 0.15 * G(z - 1.435 - np.abs(x) * 0.25, 0.006))
    c = np.where(skin[:, None], sk, c)
    if not sp['old']:
        c = crest(c, x, z - 1.335, (y > 0.05).astype(float), (0.82, 0.80, 0.72))
    return c


def p_inner(g, sp, n):
    c = weave(fill(n, sp['inner']), g, 0.06)
    return seam(c, (g['UV'][:, 0] - 0.5) * 0.03, g, 0.8, g['T'])


def p_collar(g, sp, n):
    c = weave(fill(n, sp['collar']), g, 0.08)
    u = g['UV'][:, 0]
    bump(g, 0.0006 * np.sin(u * 2 * math.pi * 6))
    c = seam(c, np.minimum(np.abs(u - 0.06), np.abs(u - 0.52)) * 0.07, g, 0.6, g['T'])
    if not sp['old']:
        c = shade(c, 1 + 0.25 * (np.abs(u - 0.29) < 0.02))
    return c


def p_sleeve(g, sp, n):
    U, V_, T = g['UV'][:, 0], g['UV'][:, 1], g['T']
    c = fill(n, sp['kimono'])
    if not sp['old']:
        c = dots_pattern(c, g['S'], g['T'], (0.55, 0.63, 0.72))
    c = weave(c, g)
    a = U * 2 * math.pi
    fold = np.sin(a * 5 + V_ * 13)
    low = sstep(0.45, 0.62, 1 - np.abs(V_ - 0.62))
    c = shade(c, 1 + 0.07 * fold * sstep(0.05, 0.3, V_) + (noise(U * 14, V_ * 40) - 0.5) * 0.14 * low)
    bump(g, (noise(U * 14, V_ * 40) - 0.5) * 0.0045 * low + 0.0012 * fold * sstep(0.1, 0.4, V_) + (noise(U * 28, V_ * 14) - 0.5) * 0.0025)
    c = seam(c, (U - 0.5) * 0.35, g, 0.6, T)
    band = sstep(0.915, 0.93, V_)
    c = np.where(band[:, None] > 0.5, weave(fill(n, sp['collar']), g), c)
    c = seam(c, (V_ - 0.915) * 0.4, g, 0.6, g['S'])
    return seam(c, (V_ - 0.075) * 0.4, g, 0.6, g['S'])


def p_hakama(g, sp, n):
    P, U, S, T = g['P'], g['UV'][:, 0], g['S'], g['T']
    z = P[:, 2]
    c = fill(n, sp['hakama'])
    if sp['old']:
        c = mix(c, (0.30, 0.22, 0.17), (np.abs(np.mod(S, 0.030) - 0.015) < 0.0018) * 0.8)
        c = mix(c, (0.05, 0.035, 0.03), (np.abs(np.mod(S + 0.006, 0.030) - 0.015) < 0.0025) * 0.8)
    else:
        c = mix(c, (0.34, 0.35, 0.37), (np.abs(np.mod(S, 0.022) - 0.011) < 0.0011) * 0.55)
    c = weave(c, g, 0.10)
    pl = np.cos(U * 2 * math.pi * 7)
    pl = np.sign(pl) * np.abs(pl) ** 0.55
    groove = G(pl + 0.15, 0.22)
    c = shade(c, 1 + 0.07 * pl - 0.14 * groove + (noise(U * 40, z * 6) - 0.5) * 0.14)
    bump(g, 0.0010 * pl - 0.0012 * groove + (noise(U * 40, z * 9) - 0.5) * 0.0030 + (noise(U * 15, z * 30) - 0.5) * 0.0022)
    c = seam(c, (U - 0.25) * 0.6, g, 0.65, T)
    c = seam(c, (z - 0.115) if not sp['tattsuke'] else (z - 0.44), g, 0.6, S)
    dust = sstep(0.32, 0.10, z) * noise(P[:, 0] * 40, P[:, 1] * 40, z * 40)
    return mix(c, (0.33, 0.27, 0.20), dust * 0.55)


def p_sash(g, sp, n):
    P, S, T = g['P'], g['S'], g['T']
    c = fill(n, sp['sash'])
    z = P[:, 2]
    c = mix(c, sp['accent'], (np.abs(z - 1.040) < 0.006).astype(float))
    c = mix(c, (0.06, 0.05, 0.05), (np.abs(np.abs(z - 1.040) - 0.010) < 0.002).astype(float))
    rib = np.sign(np.sin(S * 1400 + np.sin(T * 700) * 2))
    bump(g, 0.0005 * rib + 0.0009 * np.sin(z * 520) + (noise(S * 40, z * 60) - 0.5) * 0.0025)
    rough(g, 0.62)
    return shade(c, 1 + 0.12 * rib + 0.08 * np.sin(z * 520) + (noise(S * 50, z * 140) - 0.5) * 0.25)


def p_leather(g, sp, n):
    P, S, V_ = g['P'], g['S'], g['UV'][:, 1]
    c = fill(n, sp['leather'])
    nz = noise(P[:, 0] * 140, P[:, 1] * 140, P[:, 2] * 140)
    c = shade(c, 0.85 + 0.45 * nz + 0.3 * (noise(P[:, 0] * 30, P[:, 1] * 30, P[:, 2] * 30) - 0.5))
    bump(g, 0.00045 * noise(P[:, 0] * 520, P[:, 1] * 520, P[:, 2] * 520) + 0.0007 * nz
         + 0.0012 * (noise(P[:, 0] * 45, P[:, 1] * 45, P[:, 2] * 45) - 0.5))
    rough(g, 0.42 + 0.3 * nz)
    for k in (0.25, 0.5, 0.75):
        bump(g, 0.0016 * G(V_ - k, 0.022))
        c = mix(c, (0.04, 0.03, 0.03), sstep(0.03, 0.015, np.abs(V_ - k)))
    for e in (0.05, 0.95):
        groove = G(V_ - e - (0.035 if e < 0.5 else -0.035), 0.014)
        c = mix(c, (0.62, 0.50, 0.32), G(V_ - e, 0.012) * (np.sin(S * 900) > 0))
        c = shade(c, 1 - 0.35 * groove)
        bump(g, -0.0009 * groove)
    return c


def p_lamellar(g, sp, n):
    P, S, T = g['P'], g['S'], g['T']
    c = fill(n, (0.11, 0.105, 0.11))
    row = np.mod(T / 0.030, 1.0)
    plate = np.floor(S / 0.022 + 0.5 * np.floor(T / 0.030))
    fr = np.mod(S / 0.022 + 0.5 * np.floor(T / 0.030), 1.0)
    c = shade(c, 0.7 + 0.6 * sstep(0.0, 0.75, row) + 0.25 * noise(plate * 3.1, np.floor(T / 0.030) * 7.7))
    c = shade(c, 1 - 0.55 * sstep(0.10, 0.0, fr))
    c = mix(c, (0.62, 0.60, 0.58), G(row - 0.86, 0.06) * 0.35)
    lace = (np.abs(np.mod(S, 0.022) - 0.011) < 0.0030) & (row < 0.42)
    c = mix(c, sp['accent'], lace * (0.65 + 0.35 * (np.sin(T * 1400) > 0)))
    nz = noise(P[:, 0] * 180, P[:, 1] * 180, P[:, 2] * 180)
    bump(g, 0.0024 * sstep(0.0, 0.9, row) * sstep(0.0, 0.16, fr) * sstep(1.0, 0.84, fr) + 0.0011 * lace + 0.0003 * nz)
    rough(g, 0.30 + 0.25 * nz)
    rough(g, 0.85, lace.astype(float))
    g['m'] = np.where(lace, 0.0, 0.45)
    return shade(c, 0.85 + 0.35 * nz)


def p_vest(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    c = weave(fill(n, (0.060, 0.055, 0.058)), g, 0.16, 0.006)
    c = shade(c, 1 + (noise(x * 30, y * 30, z * 8) - 0.5) * 0.3)
    bump(g, (noise(x * 30, y * 30, z * 8) - 0.5) * 0.0035 + (noise(x * 14, y * 14, z * 36) - 0.5) * 0.0025)
    c = mix(c, sp['accent'], G(g['UV'][:, 1] - 0.035, 0.014) * 0.8)
    c = seam(c, np.where(y > 0, np.abs(x), 1.0), g, T=z)
    c = seam(c, np.where(y > 0, np.abs(x) - 0.12 - (z - 1.2) * 0.25, 1.0), g, 0.6, z)
    return crest(c, x, z - 1.345, (y > 0.05).astype(float), (0.80, 0.76, 0.66))


def p_tabi(g, sp, n):
    return weave(fill(n, (0.055, 0.065, 0.10) if not sp['old'] else (0.05, 0.045, 0.045)), g, 0.12)


def p_gaiter(g, sp, n):
    P, U = g['P'], g['UV'][:, 0]
    c = weave(fill(n, (0.115, 0.095, 0.085)), g, 0.14)
    z = P[:, 2]
    w = np.mod(z * 22 + np.sin(U * 2 * math.pi) * 0.45, 1.0)
    bump(g, 0.0022 * sstep(0, 0.5, w))
    c = shade(c, 0.75 + 0.4 * sstep(0, 0.5, w))
    return mix(c, (0.50, 0.40, 0.24), G(z - 0.40, 0.008) + G(z - 0.15, 0.006))


def p_straw(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    c = fill(n, (0.62, 0.50, 0.30))
    st = np.abs(np.sin(y * 420 + np.sin(x * 500)))
    bump(g, 0.0012 * st + 0.0006 * noise(x * 500, y * 90, z * 90))
    rough(g, 0.9)
    return shade(c, 0.75 + 0.3 * st + 0.4 * (noise(x * 500, y * 90, z * 90) - 0.5))


def p_cord(g, sp, n):
    tw = np.abs(np.sin((g['S'] + g['T']) * 700))
    bump(g, 0.0009 * tw)
    rough(g, 0.6)
    return shade(fill(n, sp['accent']), 0.75 + 0.5 * tw)


def p_skin(g, sp, n):
    c = skin_base(g, sp, n)
    P = g['P']
    z = P[:, 2]
    if g['part'].startswith('hand'):
        s = 1 if g['part'].endswith('l') else -1
        f, a, pn = hand_frame(s)
        rel = P - np.array(wrist_pos(s))
        t = rel @ np.array(f)
        off = rel @ np.array(a)
        back = -(g['N'] @ np.array(pn))
        palm = sstep(0.1, 0.6, -back)
        for tc in (0.035, 0.060):
            line = G(t - tc - off * 0.35 + 0.004 * np.sin(off * 160), 0.0013) * palm
            bump(g, -0.00045 * line)
            c = shade(c, 1 - 0.16 * line)
        c = mix(c, (0.68, 0.33, 0.27), G(t - 0.092, 0.008) * 0.45 + G(t - 0.124, 0.006) * 0.3)
        nail = np.zeros(n, bool)
        for name, off_f in FINGER_OFF.items():
            ln = FINGER_LEN[name]
            end = 0.092 + ln * 0.97 - (0.006 if name == 'pinky' else 0)
            here = np.abs(off - off_f) < 0.0095
            for frac in (SEG[0], SEG[0] + SEG[1]):
                j = end - ln * 0.97 + ln * frac
                for d in (-0.0012, 0.0012):
                    bump(g, -0.00035 * G(t - j - d, 0.0008) * here * (back > 0.2))
                c = shade(c, 1 - 0.14 * G(t - j, 0.0017) * here)
            nail |= (np.abs(off - off_f) < 0.0058) & (t > end - 0.015) & (t < end - 0.001) & (back > 0.45)
        c = mix(c, (0.82, 0.60, 0.55), nail * 0.8)
        bump(g, 0.0004 * nail)
        rough(g, 0.28, nail.astype(float))
    elif g['part'] == 'neck':
        c = shade(c, 1 - 0.08 * sstep(1.47, 1.52, z) * sstep(0.02, -0.04, P[:, 1]))
    elif g['part'] == 'ears':
        d = np.hypot(P[:, 1] - 0.012, (z - 1.602) * 0.65)
        c = mix(c, (0.70, 0.38, 0.30), 0.14 + 0 * d)
        c = shade(c, 1 - 0.30 * sstep(0.012, 0.004, d))
        bump(g, -0.002 * sstep(0.012, 0.003, d) + 0.0012 * G(d - 0.017, 0.003))
    return c


def jawmask(x, y, z):
    return sstep(1.572, 1.548, z) * sstep(-0.0, -0.02, y)


def p_face(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)
    front = sstep(0.01, -0.02, y)
    c = skin_base(g, sp, n)
    old = sp['old']
    g['r'] = g['r'] - 0.10 * (G(x, 0.02) * G(z - 1.578, 0.015) + G(x, 0.04) * G(z - 1.665, 0.02)) * front
    c = mix(c, (0.72, 0.38, 0.30), G(ax - 0.047, 0.018) * G(z - 1.585, 0.016) * 0.12 * front)
    c = shade(c, 1 - 0.13 * G(ax - 0.047, 0.014) * G(z - 1.566, 0.011) * front + 0.07 * G(ax - 0.050, 0.013) * G(z - 1.597, 0.007) * front
              + 0.08 * G(ax - 0.028, 0.02) * G(z - 1.6335, 0.004) * front)
    c = mix(c, (0.70, 0.36, 0.29), G(x, 0.012) * G(z - 1.578, 0.010) * 0.13 * front)
    c = mix(c, (0.36, 0.20, 0.17), G(ax - 0.028, 0.019) * G(z - 1.617, 0.010) * (0.42 if old else 0.30) * front)
    c = mix(c, (0.40, 0.23, 0.22), G(ax - 0.031, 0.012) * G(z - 1.6015, 0.0032) * (0.45 if old else 0.22) * front)
    bz = (1.6285 if not old else 1.6265) + 0.0045 * np.sin(np.clip((ax - 0.010) / 0.046, 0, 1) * math.pi * 0.8) + (0.10 if old else 0.06) * (ax - 0.03)
    th = (0.0046 if old else 0.0041) * (1 - 0.55 * np.clip((ax - 0.012) / 0.044, 0, 1))
    brow = sstep(1.25, 0.6, np.abs(z - bz) / th) * sstep(0.008, 0.015, ax) * sstep(0.058, 0.048, ax) * front
    grain = 0.55 + 0.9 * noise((x * 0.7 + z) * 900, (z - x * 0.7) * 160)
    c = mix(c, (0.55, 0.53, 0.50) if old else (0.045, 0.032, 0.028), brow * grain)
    bump(g, 0.0005 * brow * grain)
    c = mix(c, (0.20, 0.08, 0.06), G(ax - 0.0085, 0.0038) * G(z - 1.5705, 0.0021) * 0.95 * front)
    c = shade(c, 1 - 0.14 * G(ax - 0.0135, 0.0045) * G(z - 1.590, 0.018) * front - 0.10 * G(ax - 0.016, 0.004) * G(z - 1.575, 0.005)
              + 0.08 * G(x, 0.0045) * G(z - 1.595, 0.022) * front)
    up_edge = 1.5562 - 0.0030 * G(x, 0.005) - 10.0 * np.maximum(ax - 0.006, 0) ** 2
    lo_edge = 1.5340 + 16.0 * ax ** 2
    lips = sstep(0.0232, 0.018, ax) * sstep(0.0012, -0.0012, z - up_edge) * sstep(-0.0012, 0.0012, z - lo_edge) * front
    lc = mix(fill(n, (0.63, 0.37, 0.31) if not old else (0.52, 0.31, 0.27)), (0.50, 0.26, 0.23), (z > 1.5453).astype(float) * 0.5)
    lc = shade(lc, 1 + 0.18 * G(z - 1.5385, 0.0025) * G(x, 0.012) + 0.12 * np.sin(x * 2400) * noise(x * 600, z * 100))
    c = c * (1 - lips[:, None]) + lc * lips[:, None]
    bump(g, lips * 0.00035 * np.sin(x * 2400) * noise(x * 600, z * 100))
    rough(g, 0.34, lips)
    mline = 1.5452 + (0.0 if not old else -6.0 * x ** 2) + 1.5 * x ** 2
    mm = G(z - mline, 0.0013) * sstep(0.027, 0.021, ax) * front
    c = mix(c, (0.22, 0.07, 0.07), mm)
    bump(g, -0.0008 * mm + 0.00025 * jawmask(x, y, z) * noise(x * 700, y * 700, z * 700))
    c = shade(c, 1 - 0.18 * G(z - 1.5295, 0.003) * G(x, 0.016) * front - 0.06 * G(ax - 0.006, 0.0025) * G(z - 1.561, 0.006))
    jaw = jawmask(x, y, z) * (1 - lips)
    stub = noise(x * 700, y * 700, z * 700)
    c = mix(c, (0.23, 0.22, 0.24), jaw * (0.55 if old else 0.17) * (0.35 + stub))
    if old:
        for k, zz in enumerate((1.652, 1.663, 1.673)):
            line = G(z - zz - 0.0015 * np.sin(x * 120 + k * 2), 0.0013) * sstep(0.048, 0.025, ax) * front
            c = shade(c, 1 - 0.15 * line)
            bump(g, -0.0007 * line)
        nl = 1.571 - (ax - 0.014) * 1.55
        fold = G(z - nl, 0.0022) * sstep(0.012, 0.018, ax) * sstep(0.038, 0.030, ax) * front
        c = shade(c, 1 - 0.20 * fold)
        bump(g, -0.0011 * fold)
        for k in (-1, 0, 1):
            crow = G(z - 1.611 - k * 0.0045 - (ax - 0.048) * 0.45 * k, 0.0008) * sstep(0.046, 0.052, ax) * sstep(0.068, 0.058, ax) * front
            bump(g, -0.0004 * crow)
            c = shade(c, 1 - 0.12 * crow)
        furrow = G(ax - 0.006, 0.0018) * G(z - 1.637, 0.009) * front
        c = shade(c, 1 - 0.18 * furrow)
        bump(g, -0.0006 * furrow)
        d = (x - 0.040) + (z - 1.605) * 0.33
        span = sstep(1.562, 1.575, z) * sstep(1.668, 1.652, z) * front * sstep(0.0, 0.01, x)
        c = mix(c, (0.80, 0.50, 0.45), G(d, 0.0022) * span * 0.9)
        c = shade(c, 1 - 0.25 * G(np.abs(d) - 0.0035, 0.0014) * span)
        bump(g, (-0.0009 * G(d, 0.0016) + 0.0005 * G(np.abs(d) - 0.003, 0.0014)) * span)
    ph = np.arctan2(x, -y)
    tbl_a = np.linspace(0, math.pi, 200)
    hl = np.interp(np.abs(ph), tbl_a, [hairline(a, old) for a in tbl_a])
    roots = sstep(-0.012, 0.002, z - hl + (noise(x * 500, y * 500, z * 500) - 0.5) * 0.007)
    return mix(c, sp['hair'], roots * 0.92)


def p_lid(g, sp, n):
    c = skin_base(g, sp, n)
    V_ = g['UV'][:, 1]
    upper = g['P'][:, 2] > 1.612
    c = mix(c, (0.40, 0.23, 0.19), 0.22 + 0 * V_)
    c = mix(c, (0.07, 0.04, 0.035), np.where(upper, sstep(0.22, 0.10, V_), sstep(0.12, 0.04, V_) * 0.55))
    return shade(c, 1 - 0.15 * G(V_ - 0.55, 0.08) * upper)


def p_eye(g, sp, n):
    P = g['P']
    s = np.sign(P[:, 0])[:, None]
    ctr = s * np.array((0.0305, 0, 0)) + np.array((0, -0.0540, 1.612))
    d = P - ctr
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    look = np.tile(np.array((0.0, -1.0, 0.0)), (n, 1))
    look[:, 0] = -s[:, 0] * 0.03
    look /= np.linalg.norm(look, axis=1)[:, None]
    ang = np.degrees(np.arccos(np.clip(np.sum(d * look, 1), -1, 1)))
    c = fill(n, (0.86, 0.82, 0.78))
    c = mix(c, (0.70, 0.45, 0.42), sstep(35, 75, ang) * 0.6)
    c = mix(c, (0.20, 0.10, 0.045) if not sp['old'] else (0.17, 0.12, 0.09), sstep(29, 26, ang))
    c = mix(c, (0.03, 0.015, 0.01), sstep(3.5, 0, np.abs(ang - 27)) * 0.7)
    c = mix(c, (0.012, 0.008, 0.008), sstep(13, 11, ang))
    g['r'] = np.full(n, 0.08)
    cl = d - np.array((-0.17, -0.965, 0.2))
    return mix(c, (1, 1, 1), sstep(0.12, 0.06, np.linalg.norm(cl, axis=1)))


def p_hair(g, sp, n):
    P, S, T = g['P'], g['S'], g['T']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    c = fill(n, sp['hair'])
    a = np.arctan2(x, y - 0.01)
    if g['part'] == 'haircap':
        st, st2 = noise(a * 90 + noise(z * 30, a * 3) * 3, z * 22), noise(a * 220, z * 60)
    else:
        st, st2 = noise(S * 700, T * 28), noise(S * 1600, T * 60)
    bump(g, 0.00045 * st + 0.00025 * st2)
    rough(g, 0.45 if not sp['old'] else 0.55)
    if sp['old']:
        c = shade(c, 0.45 + 0.75 * st + 0.45 * st2)
        c = mix(c, (0.80, 0.78, 0.74), np.clip(st2 - 0.72, 0, 1) * 2)
        c = mix(c, (0.16, 0.14, 0.13), np.clip(noise(a * 9, z * 8) - 0.60, 0, 1) * 1.3)
    else:
        sheen = G(np.mod(z * 7.0 + noise(a * 40, z * 5) * 0.35, 1.0) - 0.5, 0.13)
        c = shade(c, 0.55 + 0.9 * st + 0.4 * st2)
        c = c + np.array((0.07, 0.08, 0.12)) * (sheen * (0.3 + st))[:, None]
    return c


PAINTERS = {k[2:]: v for k, v in globals().items() if k.startswith('p_')}


def height_to_normal(h, m, dx, dy):
    """h: island sub-image of heights, m: its mask, dx/dy: metres per texel."""
    out = []
    for axis, d in ((1, dx), (0, dy)):
        hf = np.where(np.roll(m, -1, axis), np.roll(h, -1, axis), h)
        hb = np.where(np.roll(m, 1, axis), np.roll(h, 1, axis), h)
        cnt = np.maximum(1, np.roll(m, -1, axis).astype(int) + np.roll(m, 1, axis).astype(int))
        out.append(np.clip((hf - hb) / (cnt * d), -1.4, 1.4))
    nx, ny = -out[0], -out[1]
    l = np.sqrt(nx * nx + ny * ny + 1)
    return np.stack([nx / l, ny / l, 1 / l], -1) * 0.5 + 0.5


def dilate(img, filled, steps):
    filled = filled.copy()
    for _ in range(steps):
        acc = np.zeros_like(img)
        cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            f = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * f[..., None]
            cnt += f
        new = (~filled) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        filled |= new
    return filled


def paint_atlas(parts, spec, mat):
    """Returns (base colour, normal, occlusion-roughness-metallic) images, rows bottom-up."""
    res = ATLAS_RES[mat]
    isl = [(part, island) for part in parts if part.mat == mat for island in part.islands]
    rects = pack([(i[2][0], i[2][1], p.density) for p, i in isl], res)
    f32 = np.float32
    buf = {'id': np.full((res, res), -1, np.int32), 'P': np.zeros((res, res, 3), f32), 'N': np.zeros((res, res, 3), f32),
           'ST': np.zeros((res, res, 2), f32), 'UV': np.zeros((res, res, 2), f32), 'AO': np.ones((res, res), f32)}
    for k, ((part, island), rect) in enumerate(zip(isl, rects)):
        raster(part, island, rect, buf, k)
        x0, y0, w, h = rect
        for fi in range(island[0], island[1]):   # rewrite uvs into atlas space
            part.uvs[fi] = [((x0 + u * w) / res, (y0 + v * h) / res) for u, v in part.uvs[fi]]
    base = np.full((res, res, 3), 0.2, f32)
    nrm = np.zeros((res, res, 3), f32)
    nrm[...] = (0.5, 0.5, 1.0)
    orm = np.zeros((res, res, 3), f32)
    orm[...] = (1.0, 0.8, 0.0)
    for k, (part, island) in enumerate(isl):
        x0, y0, w, h = rects[k]
        sl = (slice(max(0, y0 - 1), y0 + h + 1), slice(max(0, x0 - 1), x0 + w + 1))
        m = buf['id'][sl] == k
        if not m.any():
            continue
        st = buf['ST'][sl][m].astype(float)
        g = {'P': buf['P'][sl][m].astype(float), 'N': buf['N'][sl][m].astype(float), 'S': st[:, 0], 'T': st[:, 1],
             'UV': buf['UV'][sl][m].astype(float), 'AO': buf['AO'][sl][m].astype(float), 'part': part.name}
        n = len(g['AO'])
        g['h'], g['r'], g['m'] = np.zeros(n), np.full(n, 0.75), np.zeros(n)
        c = PAINTERS[part.paint](g, spec, n)
        ao = g['AO']
        if part.paint == 'eye':
            ao = np.clip(ao + 0.45, 0, 1)
        elif part.paint in ('face', 'lid'):
            ao = np.clip(ao * 0.6 + 0.42, 0, 1)
        sub = base[sl]
        sub[m] = np.clip(c, 0, 1)
        sub = orm[sl]
        sub[m] = np.stack([0.25 + 0.75 * ao, np.clip(g['r'], 0.05, 1), np.clip(g['m'], 0, 1)], 1)
        hi = np.zeros(m.shape)
        hi[m] = g['h']
        sub = nrm[sl]
        sub[m] = height_to_normal(hi, m, island[2][0] / w, island[2][1] / h)[m]
    filled = buf['id'] >= 0
    for img in (base, nrm, orm):
        dilate(img, filled, PAD + 1)
    return base, nrm, orm
