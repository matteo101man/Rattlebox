"""Static interior: floors, walls, ceiling, alcove and furniture. Blender Z-up metres."""
import math
import random
from mathutils import Vector, Matrix
from geo import T, V, I4

PW = 0.16          # post width
CEIL = 3.45


class Ctx:
    def __init__(self, mi, me):
        self.i, self.e = mi, me
        self.cols = []       # (name, centre, half, yaw)
        self.doors = []      # dicts
        self.rng = random.Random(7)

    def col(self, name, cx, cy, cz, hx, hy, hz, yaw=0.0):
        self.cols.append((name, (cx, cy, cz), (hx, hy, hz), yaw))

    def col_box(self, name, x0, x1, y0, y1, z0, z1):
        self.col(name, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)


def bx(m, x0, x1, y0, y1, z0, z1, mat, bev=0.0, **kw):
    c, s = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0)
    if bev:
        m.bevel_box(c, s, mat, bev, **kw)
    else:
        m.box(c, s, mat, **kw)


def hquad(m, x0, x1, y0, y1, z, mat, key, up=True, grain=(1, 0, 0), off=None):
    pts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    m.face(pts, mat, n=(0, 0, 1 if up else -1), key=key, cc=[(p[0], p[1]) for p in pts], grain=grain, off=off)


def stud(m, x, y, z, n, r=0.035):
    """Nail-head cover (kugikakushi): a six-petal brass boss on a face with normal +-t."""
    pts = []
    for i in range(12):
        a = i * math.pi / 6
        rr = r if i % 2 == 0 else r * 0.72
        pts.append((x + rr * math.cos(a), y, z + rr * math.sin(a)))
    tip = (x, y + n * 0.016, z)
    for i in range(12):
        m.face([pts[i], pts[(i + 1) % 12], tip], "brass", n=(pts[i][0] - x, n * 2 * r, pts[i][2] - z))


# ------------------------------------------------------------ floors
def tatami_floor(c, x0, x1, y0, y1, key, unit=0.9):
    m, rng = c.i, c.rng
    nx, ny = max(1, round((x1 - x0) / unit)), max(1, round((y1 - y0) / unit))
    ux, uy = (x1 - x0) / nx, (y1 - y0) / ny
    used = [[False] * ny for _ in range(nx)]
    for j in range(ny):
        for i in range(nx):
            if used[i][j]:
                continue
            horiz = ((i // 2) + (j // 2)) % 2 == 0
            opts = [(2, 1), (1, 2)] if horiz else [(1, 2), (2, 1)]
            size = (1, 1)
            for w, h in opts:
                if i + w <= nx and j + h <= ny and not any(used[i + a][j + b] for a in range(w) for b in range(h)):
                    size = (w, h)
                    break
            w, h = size
            for a in range(w):
                for b in range(h):
                    used[i + a][j + b] = True
            ax0, ax1, ay0, ay1 = x0 + i * ux, x0 + (i + w) * ux, y0 + j * uy, y0 + (j + h) * uy
            long_x = w >= h
            bw = 0.045
            off = (rng.random(), rng.random())
            g = (1, 0, 0) if long_x else (0, 1, 0)
            # hairline seam between mats
            e = 0.004
            hquad(m, ax0, ax1, ay0, ay0 + e, -0.003, "wood_dark", key)
            hquad(m, ax0, ax0 + e, ay0 + e, ay1, -0.003, "wood_dark", key)
            ax0 += e; ay0 += e
            if long_x:
                hquad(m, ax0, ax1, ay0, ay0 + bw, 0, "tatami_border", key, grain=g)
                hquad(m, ax0, ax1, ay1 - bw, ay1, 0, "tatami_border", key, grain=g)
                hquad(m, ax0, ax1, ay0 + bw, ay1 - bw, 0, "tatami", key, grain=g, off=off)
            else:
                hquad(m, ax0, ax0 + bw, ay0, ay1, 0, "tatami_border", key, grain=g)
                hquad(m, ax1 - bw, ax1, ay0, ay1, 0, "tatami_border", key, grain=g)
                hquad(m, ax0 + bw, ax1 - bw, ay0, ay1, 0, "tatami", key, grain=g, off=off)


# ------------------------------------------------------------ walls
def post(c, x, y, z0=-0.04, z1=CEIL, w=PW, collide=True, mesh=None):
    m = mesh or c.i
    bx(m, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1, "wood_dark", bev=0.014, skip=("-z", "+z"))
    # stone footing band
    if collide:
        c.col("post", x, y, 1.5, w / 2, w / 2, 1.5)


def ribbon(m, x0, x1, fz, th, y0, y1, mat, seg=12):
    """Carved wavy board between x0..x1 with bevelled faces; centre line z = fz(t)."""
    bev = 0.006
    for i in range(seg):
        a, b = i / seg, (i + 1) / seg
        xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b
        za, zb = fz(a), fz(b)
        ha, hb = th(a) / 2, th(b) / 2
        ia, ib = max(ha - bev, 0.002), max(hb - bev, 0.002)
        for y, ym, n in ((y0, y0 + bev, -1), (y1, y1 - bev, 1)):
            m.face([(xa, y, za - ia), (xb, y, zb - ib), (xb, y, zb + ib), (xa, y, za + ia)], mat, n=(0, n, 0), grain=(1, 0, 0))
            m.face([(xa, y, za + ia), (xb, y, zb + ib), (xb, ym, zb + hb), (xa, ym, za + ha)], mat, n=(0, n, 1), grain=(1, 0, 0))
            m.face([(xa, y, za - ia), (xb, y, zb - ib), (xb, ym, zb - hb), (xa, ym, za - ha)], mat, n=(0, n, -1), grain=(1, 0, 0))
        m.face([(xa, y0 + bev, za + ha), (xb, y0 + bev, zb + hb), (xb, y1 - bev, zb + hb), (xa, y1 - bev, za + ha)], mat, n=(0, 0, 1))
        m.face([(xa, y0 + bev, za - ha), (xb, y0 + bev, zb - hb), (xb, y1 - bev, zb - hb), (xa, y1 - bev, za - ha)], mat, n=(0, 0, -1))


def disc(m, x, z, r, y0, y1, mat, n=20):
    ring = [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for y, s in ((y0, -1), (y1, 1)):
        m.face([(u, y, w) for u, w in ring], mat, n=(0, s, 0))
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        m.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat,
               n=((a[0] + b[0]) / 2 - x, 0, (a[1] + b[1]) / 2 - z))


def ranma(c, m, s0, s1, z0, z1, style):
    """Transom in the wall frame: moulded frame, openwork waves, moon and clouds."""
    H = z1 - z0
    f = 0.038
    bx(m, s0, s1, -0.042, 0.042, z0, z0 + f, "wood_light", bev=0.008, skip=("-z", "-x", "+x"))
    bx(m, s0, s1, -0.042, 0.042, z1 - f, z1, "wood_light", bev=0.008, skip=("+z", "-x", "+x"))
    mid = (s0 + s1) / 2
    for x in (s0 + f / 2, mid, s1 - f / 2):
        bx(m, x - f / 2, x + f / 2, -0.04, 0.04, z0 + f, z1 - f, "wood_light", bev=0.008, skip=("-z", "+z"))
    for half, (a, b) in enumerate(((s0 + f, mid - f / 2), (mid + f / 2, s1 - f))):
        # inner bead
        for za in (z0 + f, z1 - f - 0.012):
            bx(m, a, b, -0.022, 0.022, za, za + 0.012, "lacquer", skip=("-x", "+x"))
        for xa in (a, b - 0.012):
            bx(m, xa, xa + 0.012, -0.022, 0.022, z0 + f + 0.012, z1 - f - 0.012, "lacquer", skip=("-z", "+z"))
        if style % 2 == 0:
            for k in range(4):
                base = z0 + f + (H - 2 * f) * (0.13 + 0.245 * k)
                ph = k * 1.7 + half * 2.4 + style
                ribbon(m, a, b, lambda t, base=base, ph=ph: base + 0.04 * math.sin(t * 9.0 + ph) + 0.014 * math.sin(t * 23 + ph),
                       lambda t, ph=ph: 0.026 + 0.026 * max(0, math.sin(t * 9.0 + ph + 1.2)),
                       -0.016 + 0.003 * (k % 2), 0.016 - 0.003 * (k % 2), "wood_light", 20)
            disc(m, a + (b - a) * (0.3 if half else 0.72), z0 + H * 0.64, 0.085, -0.02, 0.02, "wood_light")
        else:
            n = 15
            for k in range(1, n):
                x = a + (b - a) * k / n
                bx(m, x - 0.0065, x + 0.0065, -0.009, 0.009, z0 + f + 0.012, z1 - f - 0.012, "wood_light", bev=0.003, skip=("-z", "+z"))
            for z, amp, th, d in ((0.56, 0.075, 0.12, 0.024), (0.3, 0.035, 0.05, 0.018)):
                zc = z0 + H * z
                ribbon(m, a, b, lambda t, zc=zc, amp=amp, h=half: zc + amp * math.sin(t * math.pi * 2 + h * 3),
                       lambda t, th=th: th * (0.35 + 0.65 * abs(math.sin(t * math.pi * 3))), -d, d, "wood_light", 22)


def wall_line(c, p0, yaw, posts, bays, name, m=None):
    """A wall along local +s from p0. posts: s positions. bays: list of (type, data) between posts."""
    m = m or c.i
    M = T(p0[0], p0[1], 0, yaw)
    for s in posts:
        w = M @ V((s, 0, 0))
        post(c, w.x, w.y, mesh=m)
    old = m.M
    m.M = M
    for k, (kind, data) in enumerate(bays):
        if kind == "none":
            continue
        s0, s1 = posts[k] + PW / 2, posts[k + 1] - PW / 2
        W = s1 - s0
        ends = ("-x", "+x")
        if kind == "wall":
            mat = data or "plaster"
            bx(m, s0, s1, -0.045, 0.045, 0.0, 0.48, "wood_dark", skip=("-x", "+x", "-z"), grain=(0, 0, 1))
            n = max(2, int(W / 0.45))
            for i in range(n + 1):
                x = s0 + 0.02 + (W - 0.04) * i / n
                bx(m, x - 0.018, x + 0.018, -0.062, 0.062, 0.02, 0.48, "wood_dark", bev=0.007, skip=("-z", "+z"))
            bx(m, s0, s1, -0.075, 0.075, 0.48, 0.535, "wood_dark", bev=0.01, skip=ends)
            bx(m, s0, s1, -0.055, 0.055, 0.0, 0.035, "wood_dark", bev=0.006, skip=("-x", "+x", "-z"))
            bx(m, s0, s1, -0.04, 0.04, 0.535, 2.0, mat, skip=("-x", "+x", "-z", "+z"))
            bx(m, s0, s1, -0.062, 0.062, 2.0, 2.1, "wood_dark", bev=0.01, skip=ends)
            bx(m, s0, s1, -0.04, 0.04, 2.1, 2.72, mat, skip=("-x", "+x", "-z", "+z"))
            w0, w1 = M @ V((s0, 0, 0)), M @ V((s1, 0, 0))
            mid = (w0 + w1) / 2
            c.col(name, mid.x, mid.y, 1.6, W / 2, 0.07, 1.6, yaw)
        else:
            bx(m, s0, s1, -0.06, 0.06, -0.05, 0.0, "wood_dark", bev=0.004, skip=("-x", "+x", "-z"))
            for t in (-0.022, 0.022):
                m.face([(s0, t - 0.005, 0.0008), (s1, t - 0.005, 0.0008), (s1, t + 0.005, 0.0008), (s0, t + 0.005, 0.0008)],
                       "iron", n=(0, 0, 1))
            bx(m, s0, s1, -0.062, 0.062, 2.0, 2.1, "wood_dark", bev=0.008, skip=ends)
            ranma(c, m, s0, s1, 2.1, 2.72, data["ranma"])
            pw = W / 4
            opened = data.get("open", ())
            for i in range(4):
                inner = i in (1, 2)
                slot = i
                if i in opened:
                    slot = 0 if i == 1 else 3
                s = s0 + pw * (slot + 0.5)
                extra = 0.0 if inner else 0.014
                if not inner:
                    s += extra / 2 if slot == 0 else -extra / 2
                t = (0.022 if inner else -0.022)
                w = M @ V((s, t, 0))
                c.doors.append(dict(kind=data["door"], name="door_%s%d_%d" % (name, k, i), pos=(w.x, w.y, 0.0),
                                    yaw=yaw + data.get("flip", 0), width=pw + extra, slot=i, open=i in opened))
        bx(m, s0, s1, -0.072, 0.072, 2.72, 2.84, "wood_dark", bev=0.012, skip=ends)
        for s in (s0 - PW / 2, s1 + PW / 2):
            for side in (-1, 1):
                stud(m, s, side * (PW / 2 + 0.002), 2.78, side)
        bx(m, s0, s1, -0.04, 0.04, 2.84, CEIL, "plaster", skip=("-x", "+x", "-z", "+z"))
        bx(m, s0, s1, -0.055, 0.055, 3.08, 3.13, "wood_dark", bev=0.008, skip=ends)
    m.M = old


def walls(c):
    shoji = lambda r, op=(), flip=0: ("door", dict(door="shoji", ranma=r, open=op, flip=flip))
    fus = lambda r, op=(), flip=0: ("door", dict(door="fusuma", ranma=r, open=op, flip=flip))
    wall = ("wall", None)
    # south (shoji, lattice facing into the hall), east
    wall_line(c, (-7, -5), 0, [0, 3.5, 7, 10.5, 14], [shoji(0, (), 180), shoji(1, (1, 2), 180), shoji(0, (2,), 180), shoji(1, (), 180)], "s")
    wall_line(c, (7, -5), 90, [0, 10 / 3, 20 / 3, 10], [shoji(1, (), 180), shoji(0, (1, 2), 180), shoji(1, (), 180)], "e")
    # west: armory and study openings
    wall_line(c, (-7, -5), 90, [0, 1.1, 4.7, 6.0, 9.6, 10], [wall, fus(1), wall, fus(0, (1, 2)), ("none", None)], "w")
    post(c, -7, 0)
    # north: tea room doors, wall behind the armour
    wall_line(c, (-7, 5), 0, [0, 1.25, 5.15, 6.5, 8.2], [wall, fus(0, (2,)), wall, wall], "n")
    # west rooms shell
    wall_line(c, (-11.2, -5), 0, [0, 2.1, 4.2], [wall, wall], "ws")
    wall_line(c, (-11.2, -5), 90, [0, 2.5, 5, 7.5, 10], [wall] * 4, "ww")
    wall_line(c, (-11.2, 0), 0, [0, 2.1, 4.2], [wall, wall], "wm")
    wall_line(c, (-11.2, 5), 0, [0, 2.1, 4.2], [wall, wall], "wn")
    # tea room shell
    wall_line(c, (-7, 5), 90, [0, 1.8, 3.6], [wall, wall], "tw")
    wall_line(c, (-7, 8.6), 0, [0, 2.17, 4.34, 6.5], [wall] * 3, "tn")
    wall_line(c, (-0.5, 5), 90, [0, 1.8, 3.6], [wall, wall], "te")


# ------------------------------------------------------------ ceiling
def ceiling(c):
    """Coffered board ceiling carried on heavy beams with brackets."""
    m = c.i
    rects = [("ceil_hall", -7, 7, -5, 5), ("ceil_west", -11.2, -7, -5, 5), ("ceil_tea", -7, -0.5, 5, 8.6)]
    for key, x0, x1, y0, y1 in rects:
        hquad(m, x0, x1, y0, y1, CEIL, "ceiling_wood", key, up=False, grain=(1, 0, 0))
        y = y0 + 0.5
        while y < y1 - 0.2:
            bx(m, x0 + 0.06, x1 - 0.06, y - 0.019, y + 0.019, CEIL - 0.032, CEIL, "wood_dark", bev=0.008, skip=("+z", "-x", "+x"))
            y += 0.5
        x = x0 + 1.75
        while x < x1 - 0.5:
            bx(m, x - 0.035, x + 0.035, y0 + 0.06, y1 - 0.06, CEIL - 0.045, CEIL, "wood_dark", bev=0.012, skip=("+z", "-y", "+y"))
            x += 1.75
    for x in (-3.5, 0.0, 3.5):
        bx(m, x - 0.11, x + 0.11, -4.95, 4.95, 3.17, CEIL - 0.004, "wood_dark", bev=0.025, skip=("+z", "-y", "+y"))
        for y, s in ((-4.92, 1), (4.92, -1)):
            # stepped bracket arms under the beam ends
            for k, (ln, z0, z1) in enumerate(((0.42, 3.09, 3.17), (0.26, 3.01, 3.09), (0.12, 2.93, 3.01))):
                a, b = sorted((y, y + s * ln))
                bx(m, x - 0.085 + 0.008 * k, x + 0.085 - 0.008 * k, a, b, z0, z1, "wood_dark", bev=0.012, skip=("+z",))
            for dy in (0.12, 0.3):
                m.cyl((x, y + s * dy, 3.165), 0.018, 0.008, "iron", 8)
    bx(m, -6.95, 6.95, -0.09, 0.09, 3.24, CEIL - 0.008, "wood_dark", bev=0.022, skip=("+z", "-x", "+x"))
    for y in (-4.93, 4.93):
        bx(m, -6.93, 6.93, y - 0.075, y + 0.075, 3.22, CEIL - 0.012, "wood_dark", bev=0.018, skip=("+z", "-x", "+x"))
    for x in (-6.93, 6.93):
        bx(m, x - 0.075, x + 0.075, -4.93, 4.93, 3.2, CEIL - 0.016, "wood_dark", bev=0.018, skip=("+z", "-y", "+y"))
    bx(m, -9.2, -9.02, -4.95, 4.95, 3.22, CEIL - 0.004, "wood_dark", bev=0.02, skip=("+z", "-y", "+y"))
    bx(m, -3.85, -3.67, 5.07, 8.55, 3.22, CEIL - 0.004, "wood_dark", bev=0.02, skip=("+z", "-y", "+y"))


# ------------------------------------------------------------ alcove
def tokonoma(c):
    m = c.i
    # raised floor
    for key, a, b in (("toko_floor", 1.28, 4.4), ("toko_floor2", 4.56, 6.92)):
        hquad(m, a, b, 5.0, 5.9, 0.14, "wood_floor", key)
        bx(m, a, b, 4.93, 5.0, 0.0, 0.14, "lacquer", bev=0.012, skip=("-z", "-x", "+x"))
    # back and sides
    bx(m, 1.2, 4.48, 5.9, 6.0, 0.14, CEIL, "plaster", faces=("-y",))
    bx(m, 4.48, 7.0, 5.9, 6.0, 0.14, CEIL, "plaster", faces=("-y",))
    bx(m, 1.2, 1.28, 5.04, 5.9, 0.0, CEIL, "plaster", faces=("+x", "-x"))
    bx(m, 4.44, 4.52, 5.04, 5.9, 0.0, CEIL, "plaster", faces=("+x", "-x"))
    bx(m, 6.92, 7.0, 5.04, 5.9, 0.0, CEIL, "plaster", faces=("-x",))
    for x in (1.2, 7.0):
        post(c, x, 5.0)
    # natural tokobashira
    zs = [i * CEIL / 18 for i in range(19)]
    m.tube([(4.48 + 0.01 * math.sin(z * 3.1), 5.0 + 0.006 * math.sin(z * 5), z) for z in zs],
           [0.079 + 0.007 * math.sin(z * 4.3) + 0.004 * math.sin(z * 11) for z in zs], 16, "wood_light", caps=False)
    c.col("tokobashira", 4.48, 5.0, 1.5, 0.09, 0.09, 1.5)
    # lintel and upper wall
    bx(m, 1.28, 4.4, 4.95, 5.05, 2.38, 2.48, "wood_dark", bev=0.012, skip=("-x", "+x"))
    bx(m, 1.28, 4.4, 4.97, 5.03, 2.48, CEIL, "plaster", faces=("-y", "+y"))
    bx(m, 4.56, 6.92, 4.95, 5.05, 2.6, 2.7, "wood_dark", bev=0.012, skip=("-x", "+x"))
    bx(m, 4.56, 6.92, 4.97, 5.03, 2.7, CEIL, "plaster", faces=("-y", "+y"))
    # scroll
    x0, x1, z0, z1, y = 2.45, 3.19, 0.68, 2.16, 5.87
    m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], "art_atlas", n=(0, -1, 0),
           uv0=[(0.002, 0.002), (0.498, 0.002), (0.498, 0.998), (0.002, 0.998)], weight=2.0)
    for z, over in ((z0 - 0.012, 0.045), (z1 + 0.012, 0.015)):
        m.tube([(x0 - over, y - 0.014, z), (x1 + over, y - 0.014, z)], 0.017, 12, "lacquer")
    for x in (x0 + 0.1, x1 - 0.1):
        m.tube([(x, y - 0.008, z1 + 0.02), ((x0 + x1) / 2, y - 0.008, z1 + 0.16)], 0.004, 4, "brass", caps=False)
    # chigaidana: staggered shelves, lower and upper cupboards
    bx(m, 4.52, 5.9, 5.52, 5.9, 1.12, 1.155, "wood_dark", bev=0.006)
    bx(m, 5.6, 6.92, 5.52, 5.9, 1.42, 1.455, "wood_dark", bev=0.006)
    bx(m, 5.72, 5.76, 5.58, 5.63, 1.155, 1.42, "wood_dark", bev=0.006, skip=("-z", "+z"))
    bx(m, 4.56, 6.92, 5.5, 5.9, 0.14, 0.52, "wood_dark", bev=0.008, skip=("-z",))
    bx(m, 4.56, 6.92, 5.5, 5.9, 2.08, 2.6, "wood_dark", bev=0.008)
    for i in range(4):
        a, b = 4.6 + i * 0.57, 4.6 + i * 0.57 + 0.55
        for z0_, z1_ in ((0.17, 0.49), (2.12, 2.56)):
            m.face([(a, 5.494, z0_), (b, 5.494, z0_), (b, 5.494, z1_), (a, 5.494, z1_)], "fusuma_paint", n=(0, -1, 0),
                   uv0=[(i * 0.25, 0.25), (i * 0.25 + 0.25, 0.25), (i * 0.25 + 0.25, 0.55), (i * 0.25, 0.55)])
            m.cyl((b - 0.06 if i % 2 == 0 else a + 0.06, 5.49, (z0_ + z1_) / 2 - 0.012), 0.014, 0.024, "brass", 10)
    books(m, 6.25, 5.7, 1.455, 4)
    bx(m, 4.75, 5.05, 5.6, 5.8, 1.155, 1.24, "lacquer", bev=0.01, skip=("-z",))
    bx(m, 4.73, 5.07, 5.58, 5.82, 1.24, 1.265, "brass", bev=0.008)
    # incense burner
    m.lathe((2.0, 5.3, 0.14), [(0, 0.02), (0.05, 0.02), (0.085, 0.07), (0.07, 0.12), (0.082, 0.13), (0.05, 0.135), (0.015, 0.175), (0, 0.18)], 20, "brass")
    for a in range(3):
        m.cyl((2.0 + 0.05 * math.cos(a * 2.09), 5.3 + 0.05 * math.sin(a * 2.09), 0.14), 0.012, 0.04, "brass", 8)
    katana_rack(m, 3.85, 5.45, 0.14, 0.0)
    # candle stand lighting the scroll
    m.lathe((3.42, 5.22, 0.14), [(0, 0), (0.09, 0), (0.085, 0.02), (0.02, 0.04), (0.012, 0.25), (0.016, 0.42), (0.06, 0.45), (0.055, 0.47), (0, 0.47)], 16, "brass")
    m.cyl((3.42, 5.22, 0.61), 0.016, 0.09, "shoji_paper", 10)
    m.lathe((3.42, 5.22, 0.71), [(0, 0), (0.011, 0.012), (0.008, 0.035), (0, 0.065)], 8, "lamp_paper", fill=0.0)
    # name board above the armour
    y = 4.93
    m.face([(-0.33, y, 2.17), (1.03, y, 2.17), (1.03, y, 2.69), (-0.33, y, 2.69)], "art_atlas", n=(0, -1, 0),
           uv0=[(0.502, 0.15), (0.998, 0.15), (0.998, 0.35), (0.502, 0.35)], weight=1.6)
    for a, b, z0_, z1_ in ((-0.37, 1.07, 2.13, 2.17), (-0.37, 1.07, 2.69, 2.73), (-0.37, -0.33, 2.17, 2.69), (1.03, 1.07, 2.17, 2.69)):
        bx(m, a, b, 4.905, 4.955, z0_, z1_, "lacquer", bev=0.01)


# ------------------------------------------------------------ furniture
def books(m, x, y, z, n, yaw=0.0):
    h = z
    for i in range(n):
        t = 0.028
        m.box((x + 0.008 * math.sin(i * 7), y, h + t / 2), (0.19, 0.25, t), "cloth_indigo" if i % 2 else "cloth_red", yaw=yaw + 4 * math.sin(i * 3), skip=("-z",))
        h += t


def sword(m, p, yaw, L=0.95):
    R = Matrix.Rotation(math.radians(yaw), 3, "Z")
    P = lambda s, z: V(p) + R @ V((s, 0, z))
    n = 16
    pts = [P(-L / 2 + L * 0.72 * i / n, 0.14 * ((i / n - 0.5) ** 2)) for i in range(n + 1)]
    m.tube(pts, 0.019, 12, "lacquer")
    end = pts[-1]
    d = (pts[-1] - pts[-2]).normalized()
    m.tube([end, end + d * 0.014], 0.042, 18, "iron")
    m.tube([end + d * 0.014, end + d * 0.27], 0.018, 12, "cloth_indigo")
    for k in range(6):
        a = end + d * (0.04 + k * 0.038)
        m.tube([a, a + d * 0.01], 0.0205, 10, "iron", caps=False)
    m.tube([end + d * 0.27, end + d * 0.29], 0.022, 12, "brass")


def katana_rack(m, x, y, z, yaw):
    for s in (-0.27, 0.27):
        bx(m, x + s - 0.025, x + s + 0.025, y - 0.075, y + 0.075, z, z + 0.04, "lacquer", bev=0.008, skip=("-z",))
        bx(m, x + s - 0.018, x + s + 0.018, y - 0.02, y + 0.02, z + 0.04, z + 0.36, "lacquer", bev=0.006, skip=("-z",))
        for h in (0.17, 0.31):
            bx(m, x + s - 0.018, x + s + 0.018, y - 0.075, y - 0.02, z + h - 0.02, z + h, "lacquer", bev=0.004)
    sword(m, (x, y - 0.05, z + 0.19), 0, 0.92)
    sword(m, (x, y - 0.05, z + 0.33), 0, 0.72)


def armour(c, x, y):
    m = c.i
    bx(m, x - 0.36, x + 0.36, y - 0.3, y + 0.3, 0.0, 0.34, "wood_dark", bev=0.015, skip=("-z",))
    bx(m, x - 0.38, x + 0.38, y - 0.32, y + 0.32, 0.34, 0.38, "lacquer", bev=0.01)
    bx(m, x - 0.2, x + 0.2, y - 0.31, y - 0.3, 0.1, 0.25, "brass", faces=("-y", "-x", "+x", "-z", "+z"))
    m.box((x, y + 0.02, 0.9), (0.05, 0.05, 1.04), "wood_dark")
    # skirt plates with lacing rows
    for i, a in enumerate((-70, -35, 0, 35, 70)):
        R = math.radians(a)
        cx, cy = x + 0.21 * math.sin(R), y - 0.17 * math.cos(R)
        for k in range(4):
            off = 0.014 * k
            m.bevel_box((cx + off * math.sin(R), cy - off * math.cos(R), 0.75 - k * 0.064), (0.14, 0.024, 0.062), "lacquer", 0.006, yaw=a)
            m.box((cx + (off + 0.014) * math.sin(R), cy - (off + 0.014) * math.cos(R), 0.768 - k * 0.064), (0.13, 0.006, 0.012), "cloth_red", yaw=a)
    # cuirass
    m.lathe((x, y, 0.77), [(0, 0), (0.17, 0.0), (0.175, 0.1), (0.215, 0.27), (0.21, 0.36), (0.13, 0.44), (0.06, 0.46), (0, 0.46)],
            28, "lacquer", sy=0.7)
    for k in range(5):
        r = 0.178 + 0.0095 * k
        m.lathe((x, y, 0.79 + k * 0.058), [(r, 0), (r + 0.008, 0.008), (r + 0.004, 0.02)], 28, "cloth_red", sy=0.72)
    # shoulder guards
    for s in (-1, 1):
        for k in range(5):
            m.bevel_box((x + s * (0.262 + 0.016 * k), y, 1.17 - k * 0.058), (0.028, 0.24 + 0.01 * k, 0.062), "lacquer", 0.006)
            m.box((x + s * (0.279 + 0.016 * k), y, 1.19 - k * 0.058), (0.006, 0.22 + 0.01 * k, 0.012), "cloth_indigo" if k % 2 else "cloth_red")
        m.tube([(x + s * 0.27, y, 1.05), (x + s * 0.33, y - 0.02, 0.82), (x + s * 0.3, y - 0.08, 0.6)], [0.055, 0.045, 0.03], 12, "cloth_indigo")
    # mask, helmet, neck guard and crest
    m.lathe((x, y - 0.015, 1.24), [(0, 0), (0.06, 0.01), (0.095, 0.07), (0.085, 0.14), (0, 0.15)], 16, "lacquer", sy=0.85)
    m.lathe((x, y - 0.015, 1.37), [(0, 0), (0.135, 0.0), (0.13, 0.06), (0.1, 0.115), (0.05, 0.145), (0.018, 0.155), (0.018, 0.175), (0, 0.175)], 28, "iron")
    for k in range(12):
        a = k * math.pi / 6
        m.tube([(x + 0.137 * math.cos(a), y - 0.015 + 0.137 * math.sin(a), 1.37), (x + 0.104 * math.cos(a), y - 0.015 + 0.104 * math.sin(a), 1.487),
                (x + 0.02 * math.cos(a), y - 0.015 + 0.02 * math.sin(a), 1.532)], 0.004, 4, "brass", caps=False)
    for k in range(3):
        r = 0.15 + 0.03 * k
        m.lathe((x, y + 0.01, 1.36 - 0.042 * k), [(r - 0.02, 0.01), (r + 0.025, -0.035)], 28, "lacquer", j0=-2, j1=16)
    for s in (-1, 1):
        pts = [(x + s * 0.02, y - 0.155, 1.43), (x + s * 0.1, y - 0.16, 1.5), (x + s * 0.16, y - 0.155, 1.6), (x + s * 0.17, y - 0.15, 1.69)]
        m.tube(pts, [0.018, 0.022, 0.016, 0.004], 4, "brass", smooth=False)
    m.cyl((x, y - 0.165, 1.405), 0.028, 0.05, "brass", 16)
    c.col_box("armour_stand", x - 0.38, x + 0.38, y - 0.32, y + 0.32, 0, 1.6)


def tansu(c, x, y, yaw, w=1.0, d=0.42, h=0.9):
    m = c.i
    old = m.M
    m.M = T(x, y, 0, yaw)
    bx(m, -w / 2, w / 2, -d / 2, d / 2, 0.06, h, "wood_light", bev=0.008, skip=("-z",))
    bx(m, -w / 2 - 0.015, w / 2 + 0.015, -d / 2 - 0.015, d / 2 + 0.015, h, h + 0.035, "wood_dark", bev=0.008)
    bx(m, -w / 2 - 0.01, w / 2 + 0.01, -d / 2 - 0.01, d / 2, 0.0, 0.06, "wood_dark", bev=0.01, skip=("-z",))
    rows = [(0.09, 0.3, 1), (0.32, 0.53, 1), (0.55, h - 0.03, 2)]
    for z0, z1, n in rows:
        for i in range(n):
            a = -w / 2 + 0.03 + i * (w - 0.04) / n
            b = a + (w - 0.04) / n - 0.02
            bx(m, a, b, -d / 2 - 0.016, -d / 2, z0, z1, "wood_light", bev=0.006, skip=("+y",))
            cx, cz = (a + b) / 2, (z0 + z1) / 2
            bx(m, cx - 0.055, cx + 0.055, -d / 2 - 0.022, -d / 2 - 0.016, cz - 0.035, cz + 0.035, "iron", bev=0.002, skip=("+y",))
            m.tube([(cx - 0.035, -d / 2 - 0.03, cz + 0.005), (cx - 0.025, -d / 2 - 0.034, cz - 0.022), (cx + 0.025, -d / 2 - 0.034, cz - 0.022), (cx + 0.035, -d / 2 - 0.03, cz + 0.005)], 0.005, 6, "brass")
            for ex in (a, b - 0.06):
                for ez in (z0, z1 - 0.045):
                    bx(m, ex, ex + 0.06, -d / 2 - 0.02, -d / 2 - 0.016, ez, ez + 0.045, "iron", faces=("-y",))
                    m.cyl((ex + 0.03, -d / 2 - 0.022, ez + 0.02), 0.006, 0.006, "brass", 6)
    m.M = old
    c.col("tansu", x, y, h / 2, w / 2 + 0.02, d / 2 + 0.02, h / 2, yaw)


def zabuton(c, x, y, yaw, mat):
    m = c.i
    old = m.M
    m.M = T(x, y, 0, yaw)
    n = 10
    S = 0.29

    def P(i, j):
        u, v = -1 + 2 * i / n, -1 + 2 * j / n
        e = (1 - u ** 4) * (1 - v ** 4)
        px, py = 1 - 0.06 * (1 - u * u) * v * v, 1 - 0.06 * (1 - v * v) * u * u
        dim = 0.022 * math.exp(-(u * u + v * v) * 14)
        return (u * S * px, v * S * py, 0.03 + 0.055 * e - dim)

    key = object()
    for i in range(n):
        for j in range(n):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            pts = [P(a, b) for a, b in q]
            for t in ((0, 1, 2), (0, 2, 3)):
                p = [pts[k] for k in t]
                m.face(p, mat, key=key, cc=[(v[0], v[1]) for v in p],
                       uv0=[(v[0] / 0.5, v[1] / 0.5) for v in p], grp=("zab", x, y))
    for i in range(n):
        for a, b in (((i, 0), (i + 1, 0)), ((n, i), (n, i + 1)), ((n - i, n), (n - i - 1, n)), ((0, n - i), (0, n - i - 1))):
            pa, pb = P(*a), P(*b)
            qa, qb = (pa[0], pa[1], 0.004), (pb[0], pb[1], 0.004)
            m.face([qa, qb, pb, pa], mat, n=((pa[0] + pb[0]), (pa[1] + pb[1]), 0))
            m.tube([pa, pb], 0.0045, 4, "cloth_red" if mat == "cloth_indigo" else "cloth_indigo", caps=False)
    for k in range(4):
        a = k * math.pi / 2 + 0.6
        m.tube([(0, 0, 0.066), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.072)], [0.005, 0.001], 5, "brass", caps=False)
    m.M = old


def wall_clock(m, x, y, z, yaw):
    """Meiji-era octagonal pendulum clock; faces local -y."""
    old = m.M
    m.M = T(x, y, z, yaw)
    R = 0.2
    octo = [(R * math.cos(math.pi / 8 + i * math.pi / 4), R * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
    m.face([(u, -0.08, w) for u, w in octo], "wood_dark", n=(0, -1, 0))
    for i in range(8):
        a, b = octo[i], octo[(i + 1) % 8]
        m.face([(a[0], -0.08, a[1]), (b[0], -0.08, b[1]), (b[0], 0, b[1]), (a[0], 0, a[1])], "wood_dark",
               n=((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2))
    n = 32
    r = 0.158
    ring = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.face([(u, -0.083, w) for u, w in ring], "art_atlas", n=(0, -1, 0),
           uv0=[(0.75 + 0.235 * u / r, 0.75 + 0.235 * w / r) for u, w in ring], weight=2.0)
    m.tube([(u * 1.06, -0.086, w * 1.06) for u, w in ring + ring[:1]], 0.009, 8, "brass", caps=False)
    bx(m, -0.1, 0.1, -0.07, 0.0, -0.52, -0.185, "wood_dark", bev=0.01)
    bx(m, -0.12, 0.12, -0.085, 0.0, -0.555, -0.52, "wood_dark", bev=0.008)
    bx(m, -0.065, 0.065, -0.072, -0.07, -0.49, -0.23, "iron", faces=("-y",))
    m.tube([(0, -0.077, -0.23), (0.015, -0.077, -0.4)], 0.004, 6, "brass")
    m.tube([(0.015, -0.074, -0.42), (0.015, -0.084, -0.42)], 0.035, 20, "brass")
    m.M = old


def oil_lamp(m, x, y, z):
    """Western-style kerosene lamp."""
    m.lathe((x, y, z), [(0, 0), (0.085, 0), (0.09, 0.015), (0.035, 0.04), (0.018, 0.09), (0.03, 0.13), (0.075, 0.16), (0.08, 0.2), (0.045, 0.235), (0.03, 0.25), (0, 0.25)], 20, "brass")
    m.lathe((x, y, z + 0.25), [(0.028, 0), (0.052, 0.05), (0.047, 0.09), (0.024, 0.15), (0.022, 0.24)], 16, "lamp_paper", fill=0.0)
    m.lathe((x, y, z + 0.32), [(0.13, 0), (0.06, 0.09), (0.04, 0.095)], 24, "ceramic")
    m.lathe((x, y, z + 0.32), [(0.04, 0.09), (0.058, 0.085), (0.126, -0.001)], 24, "lamp_paper", fill=0.0)


def hanging_lamp(m, x, y, z, top):
    """Meiji hanging oil lamp on brass chains below a beam."""
    for k in range(3):
        a = k * 2.094 + 0.5
        m.tube([(x + 0.19 * math.cos(a), y + 0.19 * math.sin(a), z + 0.075), (x, y, z + 0.42)], 0.005, 4, "brass", caps=False)
    m.tube([(x, y, z + 0.42), (x, y, top)], 0.007, 6, "brass", caps=False)
    m.lathe((x, y, z + 0.07), [(0.22, 0), (0.16, 0.055), (0.07, 0.1), (0.04, 0.105)], 28, "iron")
    m.lathe((x, y, z + 0.07), [(0.04, 0.1), (0.068, 0.093), (0.214, -0.002)], 28, "lamp_paper", fill=0.0)
    m.lathe((x, y, z - 0.1), [(0.02, 0), (0.06, 0.045), (0.055, 0.09), (0.03, 0.15), (0.028, 0.19)], 20, "lamp_paper", fill=0.0)
    m.lathe((x, y, z - 0.19), [(0, 0), (0.02, 0.01), (0.07, 0.04), (0.075, 0.075), (0.03, 0.095), (0, 0.095)], 24, "brass")


def hibachi(c, x, y):
    m = c.i
    m.lathe((x, y, 0), [(0, 0), (0.24, 0), (0.3, 0.08), (0.31, 0.24), (0.27, 0.34), (0.3, 0.37), (0.25, 0.375), (0.23, 0.3), (0, 0.3)], 32, "ceramic")
    m.lathe((x, y, 0.3), [(0, 0), (0.228, 0), (0.1, 0.035), (0, 0.045)], 20, "stone")
    for i in range(6):
        a = i * 1.1
        m.box((x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), 0.345), (0.1, 0.03, 0.028), "iron", yaw=a * 57)
    m.tube([(x - 0.01, y, 0.34), (x + 0.02, y + 0.01, 0.345)], 0.035, 8, "lamp_paper")
    for i in range(3):
        a = i * 2.09
        m.tube([(x + 0.13 * math.cos(a), y + 0.13 * math.sin(a), 0.32), (x + 0.085 * math.cos(a), y + 0.085 * math.sin(a), 0.43)], 0.012, 6, "iron")
    m.lathe((x, y, 0.42), [(0, 0), (0.09, 0), (0.135, 0.05), (0.12, 0.12), (0.06, 0.145), (0.065, 0.16), (0.018, 0.175), (0.022, 0.2), (0, 0.205)], 28, "iron")
    m.tube([(x + 0.11, y, 0.48), (x + 0.18, y, 0.52), (x + 0.21, y, 0.58)], [0.028, 0.018, 0.012], 10, "iron")
    m.tube([(x, y - 0.11, 0.52), (x, y - 0.09, 0.64), (x, y, 0.69), (x, y + 0.09, 0.64), (x, y + 0.11, 0.52)], 0.009, 6, "iron")
    for dx in (0.17, 0.2):
        m.tube([(x + dx, y + 0.08, 0.33), (x + dx + 0.04, y + 0.2, 0.56)], 0.006, 4, "brass")
    c.col("hibachi", x, y, 0.3, 0.31, 0.31, 0.3)


def spear_rack(c, x, y):
    """Yari and naginata on a wall rack; wall is at -x."""
    m = c.i
    for z in (0.25, 1.55):
        bx(m, x - 0.06, x + 0.06, y - 0.65, y + 0.65, z - 0.04, z + 0.04, "lacquer", bev=0.012)
    bx(m, x - 0.1, x + 0.18, y - 0.68, y + 0.68, 0.0, 0.1, "wood_dark", bev=0.012, skip=("-z",))
    for i, dy in enumerate((-0.45, -0.15, 0.15, 0.45)):
        xx = x + 0.095
        m.tube([(xx, y + dy, 0.1), (xx, y + dy, 2.32)], 0.019, 10, "wood_dark" if i % 2 else "lacquer")
        m.tube([(xx, y + dy, 2.32), (xx, y + dy, 2.4)], 0.025, 10, "brass")
        if i == 3:
            m.tube([(xx, y + dy, 2.4), (xx, y + dy + 0.012, 2.55), (xx, y + dy + 0.05, 2.68), (xx, y + dy + 0.11, 2.76)], [0.02, 0.028, 0.022, 0.001], 4, "iron", smooth=False)
        else:
            m.tube([(xx, y + dy, 2.4), (xx, y + dy, 2.46), (xx, y + dy, 2.72)], [0.012, 0.028, 0.001], 4, "iron", smooth=False)
        m.tube([(xx, y + dy, 2.2), (xx, y + dy, 2.31)], [0.04, 0.022], 14, "cloth_red")
    c.col_box("spear_rack", x - 0.1, x + 0.18, y - 0.68, y + 0.68, 0, 2.4)


def desk(c, x, y, yaw):
    m = c.i
    old = m.M
    m.M = T(x, y, 0, yaw)
    bx(m, -0.55, 0.55, -0.28, 0.28, 0.3, 0.34, "wood_dark", bev=0.01)
    for sx in (-0.5, 0.5):
        bx(m, sx - 0.025, sx + 0.025, -0.25, 0.25, 0, 0.3, "wood_dark", bev=0.008, skip=("-z", "+z"))
    books(m, -0.34, 0.02, 0.34, 4)
    m.face([(-0.14, -0.2, 0.343), (0.2, -0.22, 0.343), (0.22, 0.04, 0.343), (-0.12, 0.06, 0.343)], "shoji_paper", n=(0, 0, 1))
    bx(m, 0.27, 0.39, -0.18, 0.0, 0.34, 0.37, "stone", bev=0.008, skip=("-z",))
    m.cyl((0.45, 0.14, 0.34), 0.038, 0.11, "bamboo", 12)
    for k in range(4):
        m.tube([(0.45, 0.14, 0.4), (0.45 + 0.04 * math.cos(k * 1.7), 0.14 + 0.04 * math.sin(k * 1.7), 0.58)], [0.006, 0.004], 4, "wood_light")
    oil_lamp(m, 0.12, 0.17, 0.34)
    m.M = old
    c.col("desk", x, y, 0.2, 0.57, 0.3, 0.2, yaw)


def shelf(c, x, y, yaw):
    m = c.i
    old = m.M
    m.M = T(x, y, 0, yaw)
    for sx in (-0.7, 0.7):
        bx(m, sx - 0.02, sx + 0.02, -0.18, 0.18, 0, 1.6, "wood_dark", bev=0.008, skip=("-z",))
    for k, z in enumerate((0.1, 0.6, 1.1, 1.56)):
        bx(m, -0.68, 0.68, -0.17, 0.17, z - 0.015, z + 0.015, "wood_dark", bev=0.005, skip=("-x", "+x"))
        if z < 1.5:
            books(m, -0.45, 0.02, z + 0.015, 3 + k)
            books(m, -0.18, 0.0, z + 0.015, 5 - k)
            bx(m, 0.1, 0.4, -0.12, 0.12, z + 0.015, z + 0.16 + 0.04 * k, "lacquer" if k % 2 else "wood_light", bev=0.008, skip=("-z",))
            m.lathe((0.55, 0, z + 0.015), [(0, 0), (0.05, 0), (0.08, 0.08), (0.04, 0.16), (0.05, 0.19), (0, 0.19)], 16, "ceramic")
    m.M = old
    c.col("shelf", x, y, 0.8, 0.72, 0.19, 0.8, yaw)


HANGING = ((-3.5, 0.0), (3.5, 0.0))


def furniture(c):
    m = c.i
    armour(c, 0.35, 4.55)
    tansu(c, -6.68, 0.33, 90, w=0.95)
    wall_clock(m, -6.952, 0.33, 2.02, 90)
    m.lathe((-6.68, 0.1, 0.935), [(0, 0), (0.05, 0), (0.1, 0.09), (0.05, 0.2), (0.065, 0.24), (0, 0.24)], 18, "lacquer")
    bx(m, -6.8, -6.58, 0.4, 0.68, 0.935, 1.03, "lacquer", bev=0.012, skip=("-z",))
    for x, y in HANGING:
        hanging_lamp(m, x, y, 2.62, 3.18)
    # study
    desk(c, -9.6, 2.6, 90)
    zabuton(c, -8.95, 2.6, 92, "cloth_indigo")
    shelf(c, -10.93, 1.6, 90)
    tansu(c, -9.2, 4.7, 0, w=1.2, h=0.8)
    wall_clock(m, -9.2, 4.955, 2.05, 0)
    # armory
    spear_rack(c, -11.04, -2.5)
    tansu(c, -9.4, -4.7, 180, w=1.1, h=1.0)
    for x in (-9.3, -8.5):
        bx(m, x - 0.3, x + 0.3, -0.62, -0.14, 0, 0.42, "lacquer", bev=0.012, skip=("-z",))
        bx(m, x - 0.32, x + 0.32, -0.64, -0.12, 0.42, 0.47, "lacquer", bev=0.012)
        for s in (-0.22, 0.22):
            bx(m, x + s - 0.02, x + s + 0.02, -0.655, -0.62, 0.0, 0.47, "iron", skip=("-z", "+y"))
        c.col_box("armour_chest", x - 0.32, x + 0.32, -0.66, -0.12, 0, 0.47)
    katana_rack(m, -9.4, -4.68, 1.035, 0)
    # tea room
    hibachi(c, -2.4, 7.0)
    tansu(c, -6.2, 6.3, 90, w=1.0, h=0.75)
    tansu(c, -1.9, 8.3, 0, w=1.1, h=0.7)
    for x, y, a, mt in ((-3.5, 6.35, 3, "cloth_red"), (-3.5, 7.7, -5, "cloth_red"), (-1.65, 7.0, 95, "cloth_indigo")):
        zabuton(c, x, y, a, mt)
    # hall cushions along the edges
    for x, y, a, mt in ((-5.15, 1.9, 4, "cloth_red"), (-6.55, 1.95, 90, "cloth_red"), (5.2, 3.05, -6, "cloth_indigo"),
                        (4.1, 3.8, 84, "cloth_indigo"), (-4.6, -3.9, 12, "cloth_indigo"), (4.9, -3.9, -8, "cloth_red")):
        zabuton(c, x, y, a, mt)


def build(c):
    tatami_floor(c, -6.94, 6.94, -4.94, 4.94, "floor_hall", unit=0.88)
    tatami_floor(c, -11.14, -7.06, 0.06, 4.94, "floor_study", unit=0.9)
    tatami_floor(c, -11.14, -7.06, -4.94, -0.06, "floor_arm", unit=0.9)
    tatami_floor(c, -6.94, -0.56, 5.06, 8.54, "floor_tea", unit=0.88)
    walls(c)
    ceiling(c)
    tokonoma(c)
    furniture(c)
