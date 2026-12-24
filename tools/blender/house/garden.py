"""Static exterior: engawa, eaves, walled dusk garden and sky."""
import math
import random
from mathutils import Vector, Matrix
from geo import T, V, I4
from arch import bx, hquad

GZ = -0.5          # garden ground level


def engawa(c):
    m = c.e
    hquad(m, -7.2, 9.0, -6.9, -5.06, -0.004, "wood_floor", "eng_s", grain=(1, 0, 0))
    hquad(m, 7.06, 9.0, -5.06, 5.9, -0.004, "wood_floor", "eng_e", grain=(0, 1, 0), off=(0.37, 0.11))
    # edge beams
    bx(m, -7.2, 9.1, -7.02, -6.9, -0.17, 0.004, "wood_dark", bev=0.012)
    bx(m, 9.0, 9.1, -6.9, 5.9, -0.17, 0.004, "wood_dark", bev=0.012)
    # short stilts on stones and dark void behind
    for x in [-7.1 + 1.75 * i for i in range(10)]:
        x = min(x, 9.0)
        bx(m, x - 0.055, x + 0.055, -6.99, -6.88, GZ + 0.07, -0.17, "wood_dark", bev=0.01, skip=("-z", "+z"))
        rock(m, (x, -6.94, GZ), 0.14, 0.1, 9, seed=int(x * 10) + 99)
    for y in [-5.2 + 1.85 * i for i in range(7)]:
        bx(m, 8.95, 9.06, y - 0.055, y + 0.055, GZ + 0.07, -0.17, "wood_dark", bev=0.01, skip=("-z", "+z"))
        rock(m, (9.0, y, GZ), 0.14, 0.1, 9, seed=int(y * 10) + 199)
    m.face([(-7.2, -6.6, GZ), (8.7, -6.6, GZ), (8.7, -6.6, -0.01), (-7.2, -6.6, -0.01)], "wood_dark", n=(0, -1, 0))
    m.face([(8.7, -6.6, GZ), (8.7, 5.9, GZ), (8.7, 5.9, -0.01), (8.7, -6.6, -0.01)], "wood_dark", n=(1, 0, 0))
    # outer posts + eave beams
    for x, y in [(-7.0, -6.9), (-3.5, -6.9), (0, -6.9), (3.5, -6.9), (7.0, -6.9), (8.93, -6.9), (8.93, -5), (8.93, -5 + 10 / 3),
                 (8.93, -5 + 20 / 3), (8.93, 5)]:
        bx(m, x - 0.065, x + 0.065, y - 0.065, y + 0.065, -0.004, 2.76, "wood_dark", bev=0.016, skip=("-z", "+z"))
        bx(m, x - 0.09, x + 0.09, y - 0.09, y + 0.09, -0.004, 0.035, "stone", bev=0.012, skip=("-z",))
        c.col("eave_post", x, y, 1.4, 0.065, 0.065, 1.4)
    bx(m, -7.2, 9.02, -6.97, -6.83, 2.76, 2.9, "wood_dark", bev=0.02)
    bx(m, 8.86, 9.0, -6.83, 6.2, 2.76, 2.9, "wood_dark", bev=0.02)
    c.col_box("engawa_rail_s", -7.2, 9.1, -7.05, -6.93, -0.5, 1.2)
    c.col_box("engawa_rail_e", 9.03, 9.15, -6.93, 5.9, -0.5, 1.2)
    c.col_box("engawa_end_w", -7.3, -7.15, -6.95, -5.0, -0.5, 1.2)
    # end walls of the corridors
    bx(m, -7.3, -7.2, -6.95, -5.0, GZ, 3.5, "plaster", faces=("+x",))
    bx(m, -7.22, -7.16, -6.93, -5.07, 0.48, 0.54, "wood_dark", bev=0.008)
    bx(m, 7.08, 9.0, 5.9, 6.0, GZ, 3.5, "plaster", faces=("-y",))
    bx(m, 7.08, 9.0, 5.85, 5.9, 0.48, 0.54, "wood_dark", bev=0.008)
    bx(m, 7.08, 9.0, 5.86, 5.9, -0.004, 0.48, "wood_dark", faces=("-y",), grain=(0, 0, 1))
    m.face([(8.99, 6.0, GZ), (8.99, 8.1, GZ), (8.99, 8.1, 3.3), (8.99, 6.0, 3.3)], "plaster", n=(1, 0, 0))
    c.col_box("engawa_end_n", 7.0, 9.0, 5.86, 6.0, -0.5, 3.0)


def roof(c):
    m = c.e
    hi, lo = 3.56, 2.82
    s = [(-7.35, -4.94, hi), (6.94, -4.94, hi), (9.6, -7.6, lo), (-7.35, -7.6, lo)]
    e = [(6.94, -4.94, hi), (6.94, 6.25, hi), (9.6, 6.25, lo), (9.6, -7.6, lo)]
    for poly, key, g in ((s, "roof_s", (1, 0, 0)), (e, "roof_e", (0, 1, 0))):
        m.face(poly, "ceiling_wood", n=(0, 0, -1), key=key, cc=[(p[0], p[1]) for p in poly], grain=g)
        top = [(p[0], p[1], p[2] + 0.09) for p in poly]
        m.face(top, "roof_tile", n=(0, 0, 1), grain=(0, 1, 0) if key == "roof_s" else (1, 0, 0), weight=0.3)
    sl = (hi - lo) / 2.66

    def zs(d):
        return hi - sl * d            # d = distance out from the wall line

    # rafters
    x = -7.2
    while x < 9.45:
        d0 = max(0.0, x - 6.94)
        a, b = (x, -4.94 - d0, zs(d0) - 0.045), (x, -7.55, zs(2.61) - 0.045)
        if d0 < 2.5:
            beam(m, a, b, 0.07, 0.09, "wood_dark")
        x += 0.42
    y = -7.3
    while y < 6.2:
        d0 = max(0.0, -4.94 - y)
        a, b = (6.94 + d0, y, zs(d0) - 0.045), (9.55, y, zs(2.61) - 0.045)
        if d0 < 2.5:
            beam(m, a, b, 0.07, 0.09, "wood_dark")
        y += 0.42
    beam(m, (6.94, -4.94, hi - 0.08), (9.58, -7.58, lo - 0.08), 0.13, 0.15, "wood_dark")
    # fascia and round tile ends
    bx(m, -7.35, 9.63, -7.65, -7.6, lo - 0.03, lo + 0.07, "wood_dark", bev=0.01)
    bx(m, 9.6, 9.65, -7.6, 6.25, lo - 0.03, lo + 0.07, "wood_dark", bev=0.01)
    k = 0
    x = -7.25
    while x < 9.6:
        d0 = max(0.0, x - 6.94)
        m.tube([(x, -4.94 - d0, zs(d0) + 0.11), (x, -7.66, zs(2.72) + 0.11)], 0.055, 8, "roof_tile", weight=0.3)
        x += 0.28
    y = -7.45
    while y < 6.25:
        d0 = max(0.0, -4.94 - y)
        m.tube([(6.94 + d0, y, zs(d0) + 0.11), (9.66, y, zs(2.72) + 0.11)], 0.055, 8, "roof_tile", weight=0.3)
        y += 0.28
    # upper wall band and a tiled hip roof over the house body
    x0, x1, y0, y1, ze = -11.45, 7.04, -5.04, 8.9, 3.95
    m.face([(x0, y0, 3.45), (x1, y0, 3.45), (x1, y0, ze), (x0, y0, ze)], "wood_dark", n=(0, -1, 0), weight=0.3)
    m.face([(x1, y0, 3.45), (x1, y1, 3.45), (x1, y1, ze), (x1, y0, ze)], "wood_dark", n=(1, 0, 0), weight=0.3)
    o = 0.45
    A, B, Cc, Dd = (x0 - o, y0 - o, ze - 0.1), (x1 + o, y0 - o, ze - 0.1), (x1 + o, y1 + o, ze - 0.1), (x0 - o, y1 + o, ze - 0.1)
    R0, R1 = (-6.0, 1.9, 6.3), (1.8, 1.9, 6.3)
    for poly, nrm in (((A, B, R1, R0), (0, -1, 1)), ((B, Cc, R1), (1, 0, 1)), ((Cc, Dd, R0, R1), (0, 1, 1)), ((Dd, A, R0), (-1, 0, 1))):
        m.face(list(poly), "roof_tile", n=nrm, grain=(1, 0, 0) if nrm[0] == 0 else (0, 1, 0), weight=0.25)
    for a, b in ((A, R0), (B, R1), (Cc, R1), (Dd, R0), (R0, R1)):
        m.tube([(a[0], a[1], a[2] + 0.04), (b[0], b[1], b[2] + 0.04)], 0.12, 8, "roof_tile", weight=0.25)


def beam(m, a, b, w, h, mat):
    """Rectangular timber from a to b (need not be level)."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    side = d.cross(V((0, 0, 1))).normalized()
    up = side.cross(d)
    P = lambda p, i, j: p + side * (i * w / 2) + up * (j * h / 2)
    for (i0, j0), (i1, j1), n in (((-1, -1), (1, -1), -up), ((1, -1), (1, 1), side), ((1, 1), (-1, 1), up), ((-1, 1), (-1, -1), -side)):
        m.face([P(a, i0, j0), P(a, i1, j1), P(b, i1, j1), P(b, i0, j0)], mat, n=n, grain=d)
    for p, n in ((a, -d), (b, d)):
        m.face([P(p, -1, -1), P(p, 1, -1), P(p, 1, 1), P(p, -1, 1)], mat, n=n)


def rock(m, pos, r, h, n=11, seed=0, mat="stone", flat=False):
    rng = random.Random(seed)
    rings = [(0.85, 0.0), (1.0, 0.35), (0.86, 0.75), (0.5, 0.97)] if not flat else [(0.95, 0.0), (1.0, 0.6), (0.92, 0.95), (0.6, 1.0)]
    jit = [[1 + rng.uniform(-0.22, 0.22) for _ in range(n)] for _ in rings]
    zj = [[rng.uniform(-0.07, 0.07) * (0.3 if flat else 1) for _ in range(n)] for _ in rings]
    ph = rng.uniform(0, 6.28)
    P = []
    for i, (rr, zz) in enumerate(rings):
        P.append([V((pos[0] + r * rr * jit[i][j] * math.cos(ph + 6.283 * j / n),
                     pos[1] + r * rr * jit[i][j] * math.sin(ph + 6.283 * j / n),
                     pos[2] + h * (zz + (zj[i][j] if i else 0)))) for j in range(n)])
    m._grp += 1
    grp = m._grp
    from textures import MATERIALS
    tile = MATERIALS[mat][1]
    top = V((pos[0], pos[1], pos[2] + h))
    ch = m.atlas.chart()
    R = [0.0, r, r * 1.8, r * 2.5, r * 3.0]
    for i in range(len(rings)):
        for j in range(n):
            a, b = j, (j + 1) % n
            if i < len(rings) - 1:
                q = [(i, a), (i, b), (i + 1, b), (i + 1, a)]
                pts = [P[x][y] for x, y in q]
                cc = [(6.283 * (j + (y != a)) / n * r, R[x]) for x, y in q]
                tris = ((0, 1, 2), (0, 2, 3))
            else:
                pts = [P[i][a], P[i][b], top]
                cc = [(6.283 * j / n * r, R[i]), (6.283 * (j + 1) / n * r, R[i]), (6.283 * (j + 0.5) / n * r, R[i] + r * 0.6)]
                tris = ((0, 1, 2),)
            ch.grow(cc)
            for t in tris:
                m.tri([pts[k] for k in t], [((pts[k].x + pts[k].z) / tile, (pts[k].y + pts[k].z) / tile) for k in t],
                      mat, ch, [cc[k] for k in t], grp)


def leaf(m, p, d, side, L, W, mat="foliage"):
    """One lanceolate leaf (two-sided material)."""
    p, d, side = V(p), V(d).normalized(), V(side).normalized()
    n = d.cross(side).normalized()
    if n.z < 0:
        side = -side
        n = -n
    mid = p + d * L * 0.42 + n * L * 0.04
    pts = [p, mid - side * W / 2, p + d * L - n * L * 0.06, mid + side * W / 2]
    ou = (p.x * 3.1) % 1
    ch = m.atlas.chart()
    cc = [(0, W / 2), (L * 0.42, 0), (L, W / 2), (L * 0.42, W)]
    ch.grow(cc)
    uv = [(c[0] / 0.45 + ou, c[1] / 0.45 + ou) for c in cc]
    for t in ((0, 1, 2), (0, 2, 3)):
        m.tri([pts[k] for k in t], [uv[k] for k in t], mat, ch, [cc[k] for k in t])


def rnd_dir(rng, zlo=-1.0, zhi=1.0):
    z = rng.uniform(zlo, zhi)
    a = rng.uniform(0, 6.283)
    r = math.sqrt(max(0, 1 - z * z))
    return V((r * math.cos(a), r * math.sin(a), z))


def needle_pad(m, centre, rx, rz, rng, tufts=70):
    C = V(centre)
    # ragged core of small blobs, then tufts of fine needles over it
    for i in range(9):
        a, rr = i * 2.4, (i / 9.0) ** 0.5
        r = rx * rng.uniform(0.28, 0.4)
        rock(m, (C.x + math.cos(a) * rx * 0.6 * rr, C.y + math.sin(a) * rx * 0.6 * rr, C.z - rz * 0.25 + rz * 0.3 * (1 - rr)),
             r, r * rng.uniform(0.55, 0.8), 9, seed=rng.randrange(9999), mat="foliage")
    for i in range(tufts):
        a, rr = rng.uniform(0, 6.283), math.sqrt(rng.random())
        base = C + V((math.cos(a) * rx * rr, math.sin(a) * rx * rr, rz * (0.5 - rr * rr * 0.6) + rng.uniform(-0.09, 0.05)))
        out = V((math.cos(a) * rr, math.sin(a) * rr, 0.55)).normalized()
        for k in range(8):
            d = (out + rnd_dir(rng) * 0.9).normalized()
            side = d.cross(rnd_dir(rng))
            if side.length < 1e-3:
                continue
            leaf(m, base, d, side.normalized(), rng.uniform(0.09, 0.15), 0.013)


def pine(c, x, y):
    m = c.e
    rng = random.Random(41)
    trunk = [(x, y, GZ), (x - 0.06, y + 0.02, GZ + 0.55), (x - 0.34, y + 0.1, GZ + 1.15), (x - 0.45, y + 0.12, GZ + 1.8),
             (x - 0.2, y + 0.05, GZ + 2.4), (x + 0.02, y, GZ + 3.05), (x + 0.05, y, GZ + 3.55)]
    m.tube(trunk, [0.24, 0.17, 0.14, 0.12, 0.095, 0.065, 0.035], 12, "wood_dark")
    for i in range(5):
        a = i * 1.3 + 0.4
        m.tube([(x, y, GZ + 0.18), (x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), GZ + 0.03), (x + 0.5 * math.cos(a + 0.2), y + 0.5 * math.sin(a + 0.2), GZ - 0.03)],
               [0.11, 0.06, 0.02], 6, "wood_dark", caps=False)
    pads = [(2, (-1.35, 0.35, 1.05), 0.75), (3, (0.35, -0.55, 1.62), 0.62), (3, (-1.3, -0.15, 2.05), 0.66),
            (4, (0.55, 0.45, 2.25), 0.7), (5, (-0.6, 0.1, 2.85), 0.56), (6, (0.05, 0.0, 3.62), 0.52), (4, (-0.15, -0.6, 2.6), 0.42)]
    for k, off, r in pads:
        p = V((x + off[0], y + off[1], GZ + off[2]))
        a = V(trunk[k])
        mid = a.lerp(p, 0.55) + V((0, 0, 0.14))
        m.tube([a, mid, p - V((0, 0, 0.05))], [0.06, 0.04, 0.02], 8, "wood_dark", caps=False)
        needle_pad(m, p, r, r * 0.42, rng, int(170 * r))
    c.col("pine", x, y, 0.8, 0.25, 0.25, 1.3)


def bamboo(c, x, y, n, seed, spread=0.55):
    m = c.e
    rng = random.Random(seed)
    for i in range(n):
        bx_, by = x + rng.uniform(-spread, spread), y + rng.uniform(-spread, spread)
        h = rng.uniform(2.9, 4.4)
        lx, ly = rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22)
        P = lambda t: V((bx_ + lx * t * t, by + ly * t * t, GZ + h * t))
        r = rng.uniform(0.028, 0.045)
        nodes = int(h / 0.36)
        path, rad = [], []
        for k in range(nodes + 1):
            t = k / nodes
            rr = r * (1 - 0.45 * t)
            for dt, f in ((-0.008, 1.0), (0.0, 1.17), (0.008, 1.0)):
                path.append(P(min(max(t + dt, 0), 1)) + V((0, 0, dt * 0.01)))
                rad.append(rr * f)
        m.tube(path, rad, 8, "bamboo", caps=False)
        for k in range(int(nodes * 0.35), nodes + 1):
            a = rng.uniform(0, 6.283)
            base = P(k / nodes)
            tip = base + V((math.cos(a) * 0.32, math.sin(a) * 0.32, rng.uniform(0.0, 0.18)))
            m.tube([base, tip], [0.008, 0.003], 3, "bamboo", caps=False)
            for q in range(11):
                p = base.lerp(tip, rng.uniform(0.25, 1.0))
                d = V((math.cos(a + rng.uniform(-1.4, 1.4)), math.sin(a + rng.uniform(-1.4, 1.4)), rng.uniform(-0.75, 0.15)))
                leaf(m, p, d, d.cross(V((0, 0, 1))) + rnd_dir(rng) * 0.4, rng.uniform(0.16, 0.26), 0.038)
    c.col("bamboo", x, y, 1.0, spread, spread, 1.5)


def shrub(c, x, y, r, seed, leaves=380):
    m = c.e
    rng = random.Random(seed)
    m.lathe((x, y, GZ), [(0, 0.02), (r * 0.8, 0.04), (r * 0.82, r * 0.4), (r * 0.55, r * 0.66), (0, r * 0.76)], 12, "foliage")
    for i in range(leaves):
        d = rnd_dir(rng, 0.0, 1.0)
        p = V((x + d.x * r * 0.82, y + d.y * r * 0.82, GZ + 0.05 + d.z * r * 0.74))
        ld = (d + rnd_dir(rng) * 0.9).normalized()
        leaf(m, p, ld, ld.cross(rnd_dir(rng)) + V((0.001, 0, 0)), rng.uniform(0.07, 0.11), 0.045)


def grass(c, x, y, seed, n=26, h=0.3):
    m = c.e
    rng = random.Random(seed)
    for i in range(n):
        a = rng.uniform(0, 6.283)
        base = V((x + rng.uniform(-0.09, 0.09), y + rng.uniform(-0.09, 0.09), GZ))
        d = V((math.cos(a) * 0.45, math.sin(a) * 0.45, rng.uniform(0.6, 1.0)))
        leaf(m, base, d, V((-math.sin(a), math.cos(a), 0)), h * rng.uniform(0.6, 1.2), 0.022)


def lantern(c, x, y):
    m = c.e
    z = GZ
    m.lathe((x, y, z), [(0, 0), (0.34, 0), (0.34, 0.08), (0.26, 0.14), (0.2, 0.19), (0, 0.19)], 6, "stone", smooth=False)
    m.lathe((x, y, z + 0.19), [(0, 0), (0.14, 0), (0.12, 0.1), (0.1, 0.3), (0.12, 0.52), (0.15, 0.6), (0, 0.6)], 12, "stone")
    m.lathe((x, y, z + 0.79), [(0, 0), (0.17, 0), (0.28, 0.09), (0.28, 0.15), (0, 0.15)], 6, "stone", smooth=False)
    zz = z + 0.94
    for i in range(6):
        a = i * math.pi / 3
        m.box((x + 0.17 * math.cos(a), y + 0.17 * math.sin(a), zz + 0.14), (0.055, 0.055, 0.28), "stone", yaw=math.degrees(a), skip=("-z", "+z"))
    m.lathe((x, y, zz), [(0, 0.03), (0.1, 0.03), (0.11, 0.25), (0, 0.25)], 6, "lamp_paper", fill=0.0, smooth=False)
    m.lathe((x, y, zz + 0.28), [(0, 0), (0.22, 0), (0.45, 0.05), (0.47, 0.085), (0.24, 0.14), (0.09, 0.24), (0, 0.24)], 6, "stone", smooth=False)
    m.lathe((x, y, zz + 0.52), [(0, 0), (0.08, 0), (0.1, 0.07), (0.05, 0.13), (0, 0.18)], 12, "stone")
    c.col("lantern", x, y, 0.5, 0.36, 0.36, 1.0)


def garden_wall(c, x0, y0, x1, y1, inward):
    m = c.e
    d = V((x1 - x0, y1 - y0, 0))
    L = d.length
    yaw = math.degrees(math.atan2(d.y, d.x))
    old = m.M
    m.M = T(x0, y0, 0, yaw)
    bx(m, 0, L, -0.1, 0.1, GZ, 1.55, "plaster", skip=("-z",), weight=0.7)
    bx(m, 0, L, -0.13, 0.13, GZ, -0.14, "stone", bev=0.025, skip=("-z",))
    # irregular stone footing course
    rng = random.Random(int(L * 100 + x0 * 7 + y0))
    s = 0.0
    while s < L - 0.1:
        w = rng.uniform(0.25, 0.55)
        for side in (-1, 1):
            m.bevel_box((s + min(w, L - s) / 2, side * 0.13, GZ + 0.13), (min(w, L - s) - 0.02, 0.08, rng.uniform(0.24, 0.34)), "stone", 0.03, skip=("-z",))
        s += w
    n = max(1, int(L / 2.0))
    for i in range(n + 1):
        s = 0.08 + (L - 0.16) * i / n
        bx(m, s - 0.06, s + 0.06, -0.14, 0.14, -0.14, 1.6, "wood_dark", bev=0.016, skip=("-z",))
    bx(m, 0, L, -0.12, 0.12, 1.3, 1.38, "wood_dark", bev=0.012)
    bx(m, 0, L, -0.16, 0.16, 1.55, 1.63, "wood_dark", bev=0.012)
    for side in (-1, 1):
        pts = [(0, side * 0.3, 1.63), (L, side * 0.3, 1.63), (L, 0, 1.86), (0, 0, 1.86)]
        m.face(pts, "roof_tile", n=(0, side, 1.2), grain=(1, 0, 0), weight=0.6)
        m.face([(0, side * 0.3, 1.625), (L, side * 0.3, 1.625), (L, side * 0.16, 1.625), (0, side * 0.16, 1.625)], "wood_dark", n=(0, 0, -1))
        s = 0.1
        while s < L - 0.05:
            m.tube([(s, side * 0.33, 1.655), (s, side * 0.02, 1.895)], 0.042, 7, "roof_tile", weight=0.5)
            s += 0.24
    m.tube([(0, 0, 1.92), (L, 0, 1.92)], 0.07, 10, "roof_tile", weight=0.6)
    for s, nx in ((0, -1), (L, 1)):
        m.face([(s, -0.3, 1.63), (s, 0.3, 1.63), (s, 0, 1.86)], "wood_dark", n=(nx, 0, 0))
    m.M = old
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    c.col("garden_wall", mx, my, 0.75, L / 2, 0.13, 1.25, yaw)


def garden(c):
    m = c.e
    hquad(m, -7.3, 13.0, -12.1, -6.6, GZ, "ground", "ground")
    hquad(m, 8.7, 13.0, -6.6, 8.1, GZ, "ground", "ground")
    garden_wall(c, -7.3, -12.0, 13.0, -12.0, 1)
    garden_wall(c, 13.0, -12.0, 13.0, 8.0, 1)
    garden_wall(c, -7.3, -6.95, -7.3, -12.0, 1)
    garden_wall(c, 13.0, 8.0, 8.99, 8.0, 1)
    # shoe stone and stepping stones
    rock(m, (0.0, -7.55, GZ), 0.55, 0.24, 12, seed=1, flat=True)
    rng = random.Random(5)
    for i, (x, y) in enumerate([(0.3, -8.45), (1.15, -8.9), (1.95, -9.55), (3.0, -9.65), (4.1, -9.3), (5.2, -9.55), (6.3, -9.95),
                                 (7.45, -9.75), (8.5, -9.3), (9.35, -8.55), (10.3, -7.75), (10.55, -6.6), (10.3, -5.4), (10.65, -4.2), (10.5, -3.0)]):
        rock(m, (x, y, GZ), rng.uniform(0.27, 0.36), 0.075, 12, seed=20 + i, flat=True)
    lantern(c, 9.95, -9.6)
    lantern(c, -4.6, -9.0)
    pine(c, 11.2, -10.3)
    bamboo(c, 11.95, 2.6, 13, 3)
    bamboo(c, -6.2, -11.0, 11, 4)
    bamboo(c, 11.9, -2.4, 7, 8, 0.4)
    bamboo(c, 2.4, -11.45, 6, 12, 0.35)
    # rock arrangements with moss and planting
    for i, (x, y, r, h) in enumerate([(-2.3, -10.7, 0.55, 0.6), (-1.6, -11.1, 0.3, 0.32), (-2.9, -10.95, 0.25, 0.2), (8.0, -11.0, 0.6, 0.75),
                                       (8.75, -11.25, 0.34, 0.35), (12.0, 0.2, 0.55, 0.7), (11.6, -0.4, 0.3, 0.3), (12.1, 6.2, 0.6, 0.55)]):
        rock(m, (x, y, GZ - 0.03), r, h, 12, seed=60 + i)
    for i, (x, y, r) in enumerate([(-3.5, -11.1, 0.55), (4.6, -11.2, 0.6), (5.6, -11.35, 0.45), (12.15, -6.9, 0.6), (12.3, -5.9, 0.42),
                                    (12.2, 4.6, 0.55), (-6.5, -8.0, 0.45), (7.0, -11.4, 0.4), (11.9, -11.2, 0.5), (9.4, 7.4, 0.45)]):
        shrub(c, x, y, r, 300 + i, int(520 * r))
    for i in range(70):
        x, y = rng.uniform(-6.9, 12.5), rng.uniform(-11.7, -10.3)
        if i % 2:
            x, y = rng.uniform(11.3, 12.6), rng.uniform(-9, 7.5)
        grass(c, x, y, 500 + i, 20, 0.28)
    for i, (x, y, r) in enumerate([(-2.2, -10.4, 0.8), (8.2, -10.6, 0.9), (11.7, 0.1, 0.8), (-5.0, -8.6, 0.6), (10.6, -9.9, 1.0), (3.4, -11.2, 0.7)]):
        m.lathe((x, y, GZ - 0.02), [(0, 0.001), (r, 0.0), (r * 0.7, 0.05), (r * 0.35, 0.08), (0, 0.09)], 18, "foliage")
    # stone water basin
    m.lathe((9.75, -5.9, GZ), [(0, 0), (0.24, 0), (0.3, 0.12), (0.34, 0.46), (0.29, 0.5), (0.24, 0.46), (0, 0.42)], 14, "stone")
    m.lathe((9.75, -5.9, GZ + 0.45), [(0, 0.0), (0.245, 0.0), (0, 0.004)], 14, "ceramic")
    m.tube([(9.75, -5.55, GZ + 0.6), (9.75, -5.85, GZ + 0.62)], 0.022, 8, "bamboo")
    m.tube([(9.75, -5.5, GZ), (9.75, -5.53, GZ + 0.66)], 0.03, 8, "bamboo")
    # low bamboo fence
    for x in [8.0 + 0.45 * i for i in range(8)]:
        m.tube([(x, -8.2 + (x - 8) * 0.12, GZ), (x, -8.2 + (x - 8) * 0.12, GZ + 0.62)], 0.026, 8, "bamboo")
    for z in (0.28, 0.5):
        m.tube([(7.85, -8.22, GZ + z), (11.3, -7.8, GZ + z)], 0.02, 8, "bamboo")


def sky(mesh):
    n, R = 48, 30.0
    z0, z1 = -1.0, 17.0
    cx, cy = 1.0, -2.0
    ch = mesh.atlas.chart(fill=0.0, weight=0.02)
    P = lambda i, z: V((cx + R * math.cos(6.283185 * i / n), cy + R * math.sin(6.283185 * i / n), z))
    for i in range(n):
        u0, u1 = 3 * i / n, 3 * (i + 1) / n
        cc = [(i, 0), (i + 1, 0), (i + 1, 1), (i, 1)]
        ch.grow(cc)
        p = [P(i, z0), P(i + 1, z0), P(i + 1, z1), P(i, z1)]
        uv = [(u0, 0.001), (u1, 0.001), (u1, 0.999), (u0, 0.999)]
        for t in ((0, 2, 1), (0, 3, 2)):
            mesh.tri([p[k] for k in t], [uv[k] for k in t], "sky", ch, [cc[k] for k in t])
        top = V((cx, cy, z1))
        cc2 = [(i, 1), (i + 1, 1), (i + 0.5, 1)]
        mesh.tri([top, P(i + 1, z1), P(i, z1)], [(0.5, 0.999)] * 3, "sky", ch, [cc2[2], cc2[1], cc2[0]])


def build(c):
    engawa(c)
    roof(c)
    garden(c)
