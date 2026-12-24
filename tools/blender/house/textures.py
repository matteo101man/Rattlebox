"""Procedural, tileable base colour textures (numpy only). All original."""
import os
import numpy as np
from common import TEXDIR, write_png


def vnoise(h, w, fy, fx, seed):
    """Periodic value noise in 0..1 with fy x fx cells."""
    g = np.random.RandomState(seed).rand(fy, fx)
    y = np.arange(h) * fy / h
    x = np.arange(w) * fx / w
    y0 = y.astype(int); x0 = x.astype(int)
    ty = y - y0; tx = x - x0
    ty = ty * ty * (3 - 2 * ty); tx = tx * tx * (3 - 2 * tx)
    y0 %= fy; x0 %= fx
    y1 = (y0 + 1) % fy; x1 = (x0 + 1) % fx
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    ty = ty[:, None]; tx = tx[None, :]
    return a * (1 - ty) * (1 - tx) + b * (1 - ty) * tx + c * ty * (1 - tx) + d * ty * tx


def fbm(h, w, fy, fx, seed, octaves=4, gain=0.55):
    s = 0; amp = 1; tot = 0
    for o in range(octaves):
        s = s + amp * vnoise(h, w, min(fy << o, h), min(fx << o, w), seed + 17 * o)
        tot += amp; amp *= gain
    return s / tot


def col(c):
    return np.array(c, float)[None, None, :]


def mix(a, b, t):
    t = np.clip(t, 0, 1)
    if np.ndim(t) == 2:
        t = t[..., None]
    return a * (1 - t) + b * t


def solid(h, w, c):
    return np.ones((h, w, 3)) * col(c)


def grid(h, w):
    y, x = np.mgrid[0:h, 0:w]
    return (y + 0.5) / h, (x + 0.5) / w


# ---- brush helpers (wrap-around so paintings tile) ----
def stamp(img, cx, cy, r, color, alpha=1.0, wrap=True, soft=1.2):
    h, w, _ = img.shape
    r = max(r, 0.6)
    x0 = int(cx - r - 2); x1 = int(cx + r + 3); y0 = int(cy - r - 2); y1 = int(cy + r + 3)
    ys = np.arange(y0, y1); xs = np.arange(x0, x1)
    if not wrap:
        ys = ys[(ys >= 0) & (ys < h)]; xs = xs[(xs >= 0) & (xs < w)]
        if len(ys) == 0 or len(xs) == 0:
            return
    d = np.sqrt((ys[:, None] - cy) ** 2 + (xs[None, :] - cx) ** 2)
    a = np.clip((r - d) / soft + 0.5, 0, 1) * alpha
    iy = ys % h; ix = xs % w
    sub = img[np.ix_(iy, ix)]
    img[np.ix_(iy, ix)] = sub * (1 - a[..., None]) + np.array(color, float) * a[..., None]


def stroke(img, pts, widths, color, alpha=1.0, wrap=True, dry=0.0, seed=1):
    """Brush stroke along a Catmull-Rom spline; 'dry' splits it into bristles."""
    rng = np.random.RandomState(seed)
    pts = np.array(pts, float)
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []; wd = []
    for i in range(1, len(p) - 2):
        n = max(int(np.linalg.norm(p[i + 1] - p[i]) / 1.2), 2)
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
            wd.append(widths[i - 1] * (1 - t) + widths[i] * t)
    if dry <= 0:
        for q, r in zip(out, wd):
            stamp(img, q[0], q[1], r, color, alpha, wrap)
        return
    br = [(rng.uniform(-1, 1), rng.uniform(0.08, 0.24), rng.uniform(0.3, 1.0)) for _ in range(34)]
    for k, (q, r) in enumerate(zip(out, wd)):
        d = (out[min(k + 1, len(out) - 1)] - out[max(k - 1, 0)])
        nrm = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
        frac = k / len(out)
        for off, th, life in br:
            if frac > life + (1 - dry):
                continue
            o = q + nrm * off * r
            stamp(img, o[0], o[1], r * th, color, alpha, wrap)


def pine_tuft(img, x, y, r, color, alpha, seed):
    rng = np.random.RandomState(seed)
    for _ in range(46):
        a = rng.uniform(np.pi * 1.02, np.pi * 1.98)
        L = r * rng.uniform(0.6, 1.15)
        bx = x + rng.uniform(-r, r) * 0.45; by = y + rng.uniform(-r, r) * 0.12
        stroke(img, [(bx, by), (bx + np.cos(a) * L, by + np.sin(a) * L * 0.55)], [1.5, 0.5], color, alpha)


# ---- materials ----
def tatami():
    n = 1024
    y, x = grid(n, n)
    img = solid(n, n, (166, 148, 92))
    img = mix(img, col((140, 138, 80)), (fbm(n, n, 4, 4, 1) - 0.45) * 2.2)
    img = mix(img, col((190, 168, 108)), (fbm(n, n, 128, 6, 2, 3) - 0.5) * 2.5)
    rib = np.abs(np.sin(np.pi * y * 112))
    img *= (0.84 + 0.2 * rib)[..., None]
    warp = (np.abs((x * 24) % 1 - 0.5) < 0.05)
    img *= (1 - 0.10 * warp)[..., None]
    img *= (0.94 + 0.12 * vnoise(n, n, 256, 256, 3))[..., None]
    return img


def border():
    n = 512
    y, x = grid(n, n)
    img = solid(n, n, (34, 44, 40))
    d1 = np.abs((x * 8) % 1 - 0.5) + np.abs((y * 8) % 1 - 0.5)
    img = mix(img, col((132, 108, 58)), ((np.abs(d1 - 0.34) < 0.05) * 0.9))
    img = mix(img, col((150, 126, 70)), (d1 < 0.1) * 0.9)
    weave = (np.sin(x * np.pi * 256) * np.sin(y * np.pi * 256))
    img *= (1 + 0.14 * weave)[..., None]
    img *= (0.85 + 0.3 * fbm(n, n, 16, 16, 4))[..., None]
    return img


def wood(n, base, dark, light, seed, planks=0, gloss_streak=0.0, rings=9.0):
    y, x = grid(n, n)
    warp = fbm(n, n, 3, 3, seed) * 2.0 + fbm(n, n, 24, 3, seed + 5) * 0.35
    pid = np.zeros((n, n), int)
    rng = np.random.RandomState(seed)
    if planks:
        pid = (y * planks).astype(int) % planks
    off = rng.rand(max(planks, 1))[pid]
    g = (y * rings + warp * 2.4 + off * 7) % 1.0
    ring = np.clip(1 - np.abs(g - 0.5) * 2, 0, 1) ** 3
    img = solid(n, n, base)
    img = mix(img, col(dark), ring * 0.85)
    img = mix(img, col(light), (fbm(n, n, 64, 2, seed + 2) - 0.5) * 2.0)
    img = mix(img, col(dark), (fbm(n, n, 256, 8, seed + 3, 2) - 0.55) * 2.2)
    if planks:
        tone = (0.82 + 0.36 * rng.rand(planks))[pid]
        img *= tone[..., None]
        fr = (y * planks) % 1.0
        gap = np.minimum(fr, 1 - fr) * (n / planks)
        img = mix(img, col((18, 10, 6)), np.clip(1.8 - gap, 0, 1) * 0.9)
        img = mix(img, col(light), ((gap > 1.8) & (gap < 3.2) & (fr < 0.5)) * 0.35)
        # staggered butt joints
        for p in range(planks):
            jx = rng.randint(n)
            m = (pid == p) & (np.abs(((x * n - jx + n / 2) % n) - n / 2) < 1.3)
            img[m] = (20, 12, 7)
    if gloss_streak:
        img = mix(img, col(light), (fbm(n, n, 6, 2, seed + 9) - 0.55) * gloss_streak)
    return img


def plaster():
    n = 512
    img = solid(n, n, (190, 170, 130))
    img = mix(img, col((164, 143, 106)), (fbm(n, n, 4, 4, 11) - 0.45) * 2.0)
    img = mix(img, col((204, 188, 152)), (fbm(n, n, 16, 16, 12) - 0.5) * 1.6)
    s = vnoise(n, n, 256, 256, 13)
    img = mix(img, col((138, 118, 84)), (s > 0.82) * 0.25)
    img = mix(img, col((214, 200, 164)), (s < 0.14) * 0.25)
    for k, (cy, cx) in enumerate(np.random.RandomState(14).rand(150, 2) * n):
        stroke(img, [(cx, cy), (cx + 7, cy + (k % 5) - 2)], [0.7, 0.5], (138, 116, 76), 0.4)
    return img


def shoji():
    n = 512
    img = solid(n, n, (222, 212, 184))
    img = mix(img, col((204, 191, 160)), (fbm(n, n, 8, 8, 21) - 0.45) * 1.8)
    img = mix(img, col((236, 229, 205)), (fbm(n, n, 64, 64, 22, 3) - 0.5) * 1.8)
    rng = np.random.RandomState(23)
    for i in range(420):
        x, y = rng.rand(2) * n; a = rng.rand() * np.pi; L = rng.uniform(5, 18)
        stroke(img, [(x, y), (x + np.cos(a) * L, y + np.sin(a) * L)], [0.55, 0.4],
               (170, 152, 116) if i % 3 else (245, 240, 222), 0.55)
    return img


def fusuma():
    """A continuous ink-and-gold landscape, tileable horizontally (4 door panels)."""
    n = 1024
    y, x = grid(n, n)
    img = solid(n, n, (196, 172, 122))
    img = mix(img, col((172, 146, 96)), (fbm(n, n, 6, 6, 31) - 0.45) * 2)
    # far and near mountains
    for i, (base, amp, c, al) in enumerate([(0.50, 0.26, (120, 118, 108), 0.5), (0.62, 0.20, (78, 80, 74), 0.7), (0.74, 0.12, (46, 50, 46), 0.75)]):
        ridge = base - amp * (fbm(1, n, 1, 5, 33 + i, 5, 0.6)[0] - 0.35)
        d = y - ridge[None, :]
        wash = np.clip(d * 140, 0, 1) * np.clip(1 - d / 0.2, 0, 1)
        wash *= 0.65 + 0.7 * fbm(n, n, 24, 24, 40 + i)
        img = mix(img, col(c), wash * al)
    # gold mist bands
    for i, (cy, th) in enumerate([(0.60, 0.035), (0.76, 0.045), (0.16, 0.05), (0.34, 0.025)]):
        d = np.abs(y - cy - 0.07 * (fbm(n, n, 2, 3, 50 + i) - 0.5)) / th
        m = np.clip((1.0 + 1.6 * (fbm(n, n, 4, 5, 60 + i) - 0.55) - d) * 3, 0, 1)
        img = mix(img, col((214, 184, 114)), m * 0.92)
    ink = (34, 30, 24)
    rng = np.random.RandomState(70)
    # pine
    stroke(img, [(130, 1040), (150, 860), (110, 700), (190, 560), (170, 430)], [34, 28, 23, 16, 9], ink, 0.95, dry=0.85, seed=2)
    stroke(img, [(150, 660), (280, 610), (380, 640), (470, 590)], [15, 10, 7, 3], ink, 0.95, dry=0.8, seed=3)
    stroke(img, [(185, 530), (90, 480), (20, 490), (-80, 450)], [12, 8, 5, 3], ink, 0.95, dry=0.8, seed=4)
    stroke(img, [(172, 440), (250, 380), (330, 385)], [9, 6, 3], ink, 0.95, dry=0.8, seed=5)
    for i, (px, py, r) in enumerate([(470, 585, 52), (380, 630, 60), (290, 600, 56), (330, 380, 58), (250, 372, 50), (170, 420, 66),
                                      (30, 480, 62), (-80, 445, 54), (90, 468, 48), (420, 610, 40), (215, 345, 40)]):
        pine_tuft(img, px, py, r, (36, 58, 40), 0.85, 80 + i)
        pine_tuft(img, px + 6, py + 12, r * 0.8, (22, 34, 26), 0.8, 180 + i)
    # reeds
    for i in range(46):
        bx = 560 + rng.rand() * 380; h = rng.uniform(80, 250); lean = rng.uniform(-60, 90)
        stroke(img, [(bx, 1030), (bx + lean * 0.3, 1030 - h * 0.6), (bx + lean, 1030 - h)], [3.5, 2.2, 0.6], (60, 54, 34), 0.85)
    # cranes
    for cx, cy, s in [(640, 250, 1.3), (790, 190, 0.95), (880, 300, 0.7)]:
        w = (238, 232, 214)
        stroke(img, [(cx - 70 * s, cy - 34 * s), (cx - 26 * s, cy - 8 * s), (cx, cy)], [2 * s, 11 * s, 14 * s], w)
        stroke(img, [(cx + 66 * s, cy - 52 * s), (cx + 24 * s, cy - 14 * s), (cx, cy)], [2 * s, 12 * s, 14 * s], w)
        stroke(img, [(cx - 70 * s, cy - 34 * s), (cx - 45 * s, cy - 22 * s)], [2 * s, 6 * s], ink)
        stroke(img, [(cx + 66 * s, cy - 52 * s), (cx + 44 * s, cy - 32 * s)], [2 * s, 6 * s], ink)
        stroke(img, [(cx, cy), (cx - 8 * s, cy + 30 * s), (cx - 2 * s, cy + 50 * s)], [8 * s, 3.5 * s, 2.5 * s], w)
        stroke(img, [(cx - 8 * s, cy + 24 * s), (cx - 2 * s, cy + 50 * s)], [3 * s, 3 * s], ink)
        stamp(img, cx - 2 * s, cy + 46 * s, 3 * s, (170, 40, 30))
        stroke(img, [(cx + 4 * s, cy - 4 * s), (cx + 20 * s, cy - 60 * s)], [2 * s, 1 * s], ink)
    img *= (0.93 + 0.14 * vnoise(n, n, 256, 256, 71))[..., None]
    return img


def screen():
    """Gold-leaf folding screen with red sun, waves and maple."""
    n = 1024
    y, x = grid(n, n)
    img = solid(n, n, (188, 148, 70))
    leaf = np.random.RandomState(90).rand(10, 10)
    img *= (0.86 + 0.26 * leaf[(y * 10).astype(int) % 10, (x * 10).astype(int) % 10])[..., None]
    img *= (1 - 0.18 * ((((x * 10) % 1) < 0.02) | (((y * 10) % 1) < 0.02)))[..., None]
    img = mix(img, col((226, 196, 122)), (fbm(n, n, 8, 8, 91) - 0.5) * 2)
    stamp(img, 700, 250, 130, (166, 44, 30), 0.95)
    # seigaiha waves along the bottom
    R = 64
    for row in range(8):
        cy = 700 + row * 46
        for i in range(8):
            cx = i * 128 + (64 if row % 2 else 0)
            for k, c in enumerate([(30, 52, 86), (206, 196, 168), (44, 74, 110), (206, 196, 168), (30, 52, 86)]):
                stamp(img, cx, cy, R * (1 - k * 0.19), c)
    # maple boughs
    ink = (52, 30, 18)
    stroke(img, [(-20, 120), (160, 200), (300, 170), (450, 260)], [22, 15, 10, 4], ink, 1.0, dry=0.9, seed=8)
    stroke(img, [(160, 200), (200, 320), (290, 390)], [10, 7, 3], ink, 1.0, dry=0.9, seed=9)
    rng = np.random.RandomState(92)
    for cx, cy, s, num in [(440, 260, 80, 45), (300, 160, 90, 55), (290, 390, 70, 35), (120, 150, 80, 40), (200, 320, 50, 20)]:
        for _ in range(num):
            px = cx + rng.randn() * s * 0.55; py = cy + rng.randn() * s * 0.38
            c = [(152, 40, 24), (186, 76, 28), (112, 28, 22)][rng.randint(3)]
            a0 = rng.rand() * 6.28
            for k in range(5):
                a = a0 + k * 1.2566
                stroke(img, [(px, py), (px + np.cos(a) * 17, py + np.sin(a) * 17)], [4.5, 0.6], c, 0.95)
    img *= (0.92 + 0.16 * vnoise(n, n, 256, 256, 93))[..., None]
    return img


def art():
    """Atlas: left half hanging scroll, top right clock dial, bottom right name board."""
    n = 1024
    img = solid(n, n, (60, 40, 30))
    paper = solid(n, n, (222, 212, 186))
    paper = mix(paper, col((200, 186, 154)), (fbm(n, n, 8, 8, 100) - 0.45) * 2)
    paper *= (0.95 + 0.1 * vnoise(n, n, 256, 256, 101))[..., None]
    # scroll mount (brocade) + paper
    y, x = grid(n, n)
    br = solid(n, n, (48, 52, 70))
    d = np.abs((x * 32) % 1 - 0.5) + np.abs((y * 32) % 1 - 0.5)
    br = mix(br, col((140, 118, 72)), (np.abs(d - 0.3) < 0.07) * 0.8)
    img[:, :512] = br[:, :512]
    img[120:170, 40:472] = (164, 134, 78); img[884:934, 40:472] = (164, 134, 78)
    img[170:884, 40:472] = paper[170:884, 40:472]
    ink = (20, 18, 16)
    sc = img[170:884, 40:472]  # view 714 x 432
    # abstract: one torrent-like sweep, a heavy crossing blot, splashes
    stroke(sc, [(120, 40), (215, 150), (150, 300), (245, 430), (195, 560), (250, 690)], [30, 24, 9, 26, 15, 2], ink, 0.93, wrap=False, dry=0.8, seed=12)
    stroke(sc, [(45, 320), (150, 255), (260, 250), (385, 180)], [6, 40, 26, 3], ink, 0.9, wrap=False, dry=0.95, seed=13)
    stroke(sc, [(330, 330), (290, 420), (330, 520)], [14, 9, 1], ink, 0.85, wrap=False, dry=0.7, seed=15)
    stroke(sc, [(60, 500), (130, 470), (190, 480)], [2, 11, 2], (70, 66, 60), 0.75, wrap=False, dry=0.6, seed=14)
    rs = np.random.RandomState(16)
    for _ in range(70):
        px, py = 120 + rs.randn() * 70, 250 + rs.randn() * 120
        stamp(sc, px, py, rs.uniform(1.0, 4.5) * (1 + 2 * (rs.rand() > 0.93)), ink, 0.8, wrap=False, soft=2)
    sc[590:650, 340:396] = (164, 38, 28)
    for a, b in [((350, 602), (386, 602)), ((368, 596), (368, 640)), ((352, 622), (384, 622)), ((352, 638), (386, 634))]:
        stroke(sc, [a, b], [3, 3], (226, 208, 184), 1.0, wrap=False)
    # clock dial
    cl = img[0:512, 512:1024]
    cl[:] = (70, 42, 24)
    stamp(cl, 256, 256, 244, (176, 138, 70), wrap=False)
    stamp(cl, 256, 256, 224, (60, 44, 26), wrap=False)
    stamp(cl, 256, 256, 216, (226, 218, 192), wrap=False)
    for i in range(60):
        a = i / 60 * 2 * np.pi
        r0, r1, w = (166, 204, 7.0) if i % 5 == 0 else (192, 204, 2.0)
        stroke(cl, [(256 + np.sin(a) * r0, 256 - np.cos(a) * r0), (256 + np.sin(a) * r1, 256 - np.cos(a) * r1)], [w, w], ink, 1, wrap=False)
    stroke(cl, [(256, 256), (170, 205)], [11, 4], ink, 1, wrap=False)
    stroke(cl, [(256, 256), (330, 100)], [8, 2], ink, 1, wrap=False)
    stamp(cl, 256, 256, 16, (130, 98, 48), wrap=False)
    # name board: abstract bold brush marks on dark lacquered wood
    nb = img[512:1024, 512:1024]
    nb[:] = wood(1024, (92, 58, 32), (52, 30, 16), (128, 86, 48), 102)[:512, :512]
    nb[0:152, :] = nb[0:152, :] * 0.4; nb[360:, :] = nb[360:, :] * 0.4
    gold = (206, 172, 96)
    for i, cx in enumerate([110, 256, 402]):
        rng = np.random.RandomState(110 + i)
        for k in range(5):
            a = (cx + rng.uniform(-45, 25), 190 + k * 26 + rng.uniform(-15, 15))
            b = (a[0] + rng.uniform(20, 70), a[1] + rng.uniform(-25, 45))
            stroke(nb, [a, ((a[0] + b[0]) / 2 + 6, (a[1] + b[1]) / 2 - 8), b], [9, 7, 2], gold, 1, wrap=False)
    return img


def ceiling():
    img = wood(512, (112, 74, 44), (70, 44, 26), (140, 98, 60), 41, planks=4, rings=12)
    return img


def stone():
    n = 512
    img = solid(n, n, (122, 120, 112))
    img = mix(img, col((82, 82, 78)), (fbm(n, n, 6, 6, 120) - 0.45) * 3)
    s = vnoise(n, n, 256, 256, 121)
    img = mix(img, col((60, 58, 54)), (s > 0.72) * 0.6)
    img = mix(img, col((180, 176, 164)), (s < 0.18) * 0.5)
    img = mix(img, col((78, 92, 52)), (fbm(n, n, 5, 5, 122, 6, 0.7) - 0.58) * 6)
    return img


def ground():
    n = 1024
    img = solid(n, n, (112, 106, 92))
    rng = np.random.RandomState(130)
    img = mix(img, col((90, 84, 72)), (fbm(n, n, 8, 8, 131) - 0.45) * 2)
    cols = [(150, 142, 124), (80, 76, 68), (128, 118, 100), (170, 164, 148), (100, 98, 92)]
    for i in range(5200):
        x, y = rng.rand(2) * n
        stamp(img, x, y, rng.uniform(2.0, 6.0), cols[i % 5], 0.9)
    moss = np.clip((fbm(n, n, 4, 4, 132, 6, 0.65) - 0.52) * 9, 0, 1)
    mc = mix(solid(n, n, (60, 82, 36)), col((94, 112, 50)), (vnoise(n, n, 200, 200, 133) - 0.3) * 1.6)
    return mix(img, mc, moss)


def rooftile():
    n = 512
    y, x = grid(n, n)
    fx = (x * 6) % 1.0; fy = (y * 4) % 1.0
    img = solid(n, n, (74, 78, 84))
    rnd = 0.55 + 0.6 * np.sin(np.pi * np.clip(fx * 1.6, 0, 1)) * (fx < 0.625) + 0.2 * (fx >= 0.625)
    img *= rnd[..., None]
    img *= (0.75 + 0.3 * fy)[..., None]
    img = mix(img, col((24, 26, 30)), (fy > 0.93) * 0.85)
    img *= (0.8 + 0.4 * fbm(n, n, 8, 8, 140))[..., None]
    return img


def bamboo():
    n = 512
    y, x = grid(n, n)
    img = solid(n, n, (96, 122, 52))
    img = mix(img, col((140, 148, 66)), (fbm(n, n, 3, 24, 150) - 0.45) * 2.5)
    img *= (0.9 + 0.2 * vnoise(n, n, 4, 128, 151))[..., None]
    # one node per tile (tile = 0.35 m)
    d = np.abs(y - 0.5)
    img = mix(img, col((196, 186, 128)), (d < 0.022) * 0.9)
    img = mix(img, col((44, 56, 26)), ((y > 0.522) & (y < 0.545)) * 0.9)
    img = mix(img, col((52, 66, 30)), ((y > 0.455) & (y < 0.478)) * 0.7)
    return img


def foliage():
    n = 512
    img = solid(n, n, (36, 62, 36))
    rng = np.random.RandomState(160)
    cols = [(62, 96, 50), (28, 48, 30), (84, 112, 56), (44, 76, 44)]
    for i in range(2600):
        x, y = rng.rand(2) * n; a = rng.uniform(-2.3, -0.8); L = rng.uniform(10, 26)
        stroke(img, [(x, y), (x + np.cos(a) * L, y + np.sin(a) * L)], [1.6, 0.6], cols[i % 4], 0.9)
    return img


def ceramic():
    n = 512
    y, x = grid(n, n)
    img = solid(n, n, (38, 66, 96))
    img = mix(img, col((74, 118, 134)), (fbm(n, n, 4, 4, 170) - 0.42) * 3)
    img = mix(img, col((192, 186, 160)), ((fbm(n, n, 3, 8, 171) * 0.5 + (1 - y) * 0.55) - 0.66) * 7)
    s = vnoise(n, n, 128, 128, 172)
    img = mix(img, col((20, 28, 40)), (s > 0.82) * 0.55)
    for yy in (0.62, 0.66):
        img = mix(img, col((206, 196, 160)), (np.abs(y - yy) < 0.006) * 0.8)
    return img


def iron():
    n = 512
    img = solid(n, n, (46, 44, 42))
    img = mix(img, col((76, 70, 62)), (fbm(n, n, 24, 24, 180) - 0.5) * 2.4)
    img = mix(img, col((22, 20, 20)), (vnoise(n, n, 64, 64, 181) - 0.6) * 3)
    img = mix(img, col((88, 56, 36)), (fbm(n, n, 6, 6, 182) - 0.62) * 3)
    return img


def lacquer():
    n = 512
    img = solid(n, n, (104, 30, 22))
    img = mix(img, col((68, 18, 16)), (fbm(n, n, 5, 5, 190) - 0.45) * 2.4)
    img = mix(img, col((136, 48, 30)), (fbm(n, n, 40, 3, 191) - 0.55) * 2.0)
    return img


def cloth(base, pat, seed):
    """Asanoha-like geometric weave."""
    n = 512
    img = solid(n, n, base)
    step = 128; rowh = step * 0.5
    ink = np.zeros((n, n, 3))
    for j in range(8):
        for i in range(4):
            cx = i * step + (step / 2 if j % 2 else 0); cy = j * rowh
            for dx, dy in [(64, 0), (-64, 0), (0, 64), (0, -64), (32, 32), (-32, 32), (32, -32), (-32, -32)]:
                stroke(img, [(cx, cy), (cx + dx * 0.9, cy + dy * 0.9)], [1.6, 1.6], pat, 0.6)
    y, x = grid(n, n)
    img *= (1 + 0.12 * np.sin(x * np.pi * 256) * np.sin(y * np.pi * 256))[..., None]
    img *= (0.82 + 0.36 * fbm(n, n, 12, 12, seed))[..., None]
    return img


def lamppaper():
    n = 512
    y, x = grid(n, n)
    img = solid(n, n, (255, 205, 128))
    img = mix(img, col((255, 236, 184)), np.exp(-((y - 0.58) ** 2) * 9))
    img = mix(img, col((214, 140, 70)), (fbm(n, n, 24, 24, 200) - 0.5) * 1.4)
    img = mix(img, col((186, 120, 60)), (np.abs(y - 0.5) - 0.34) * 3)
    return img


def brass():
    n = 512
    img = solid(n, n, (168, 130, 62))
    img = mix(img, col((214, 176, 98)), (fbm(n, n, 64, 4, 210) - 0.5) * 2.5)
    img = mix(img, col((92, 72, 38)), (fbm(n, n, 8, 8, 211) - 0.52) * 3)
    return img


def sky():
    """Dusk sky cylinder: u wraps, v=0 is the zenith side (top of image)."""
    n = 1024
    y, x = grid(n, n)
    stops = [(0.0, (16, 22, 48)), (0.35, (36, 48, 88)), (0.6, (92, 82, 122)), (0.74, (184, 112, 106)), (0.83, (232, 156, 96)), (1.0, (150, 92, 80))]
    img = np.zeros((n, n, 3))
    for k in range(3):
        img[..., k] = np.interp(y, [s[0] for s in stops], [s[1][k] for s in stops])
    cl = np.clip((fbm(n, n, 24, 3, 220, 5) - 0.52) * 5, 0, 1) * np.clip(1 - np.abs(y - 0.62) / 0.2, 0, 1)
    img = mix(img, col((74, 56, 92)), cl * 0.85)
    rng = np.random.RandomState(221)
    for i in range(260):
        sx, sy = rng.rand() * n, rng.rand() ** 1.6 * n * 0.45
        stamp(img, sx, sy, rng.uniform(0.6, 1.4), (230, 232, 255), rng.uniform(0.3, 0.9))
    for i, (base, amp, c) in enumerate([(0.80, 0.09, (66, 56, 88)), (0.855, 0.06, (34, 34, 56))]):
        ridge = base - amp * (fbm(1, n, 1, 7, 230 + i, 5, 0.55)[0] - 0.4) * 2
        img = mix(img, col(c), np.clip((y - ridge[None, :]) * n, 0, 1))
    # distant tree line
    rng = np.random.RandomState(233)
    for i in range(420):
        tx = rng.rand() * n; h = rng.uniform(10, 46)
        stroke(img, [(tx, 0.93 * n), (tx, 0.93 * n - h)], [h * 0.22, 0.5], (20, 24, 34), 1.0)
    img[int(0.925 * n):] = (20, 24, 34)
    return img


# name -> (generator, tile size in metres, roughness)
MATERIALS = {
    "tatami": (tatami, 0.9, 0.85),
    "tatami_border": (border, 0.25, 0.9),
    "wood_floor": (lambda: wood(1024, (118, 68, 36), (70, 36, 18), (160, 102, 56), 51, planks=8, gloss_streak=1.4, rings=14), 1.2, 0.3),
    "wood_dark": (lambda: wood(512, (70, 44, 28), (36, 22, 14), (98, 64, 40), 52), 0.7, 0.55),
    "wood_light": (lambda: wood(512, (168, 124, 76), (122, 84, 48), (196, 154, 102), 53), 0.6, 0.6),
    "ceiling_wood": (ceiling, 1.4, 0.7),
    "plaster": (plaster, 1.6, 0.95),
    "shoji_paper": (shoji, 0.9, 0.9),
    "fusuma_paint": (fusuma, 1.0, 0.8),
    "screen_paint": (screen, 1.0, 0.5),
    "art_atlas": (art, 1.0, 0.8),
    "stone": (stone, 0.9, 0.9),
    "ground": (ground, 2.6, 1.0),
    "roof_tile": (rooftile, 1.2, 0.6),
    "bamboo": (bamboo, 0.35, 0.5),
    "foliage": (foliage, 0.45, 0.9),
    "ceramic": (ceramic, 0.6, 0.2),
    "iron": (iron, 0.5, 0.45),
    "lacquer": (lacquer, 0.6, 0.25),
    "cloth_indigo": (lambda: cloth((40, 48, 88), (158, 156, 160), 240), 0.5, 0.95),
    "cloth_red": (lambda: cloth((118, 36, 38), (196, 156, 98), 241), 0.5, 0.95),
    "lamp_paper": (lamppaper, 0.5, 0.9),
    "brass": (brass, 0.3, 0.35),
    "sky": (sky, 1.0, 1.0),
}


# name -> (normal strength, roughness variation, metallic, normal size)
PBR = {
    "tatami": (2.2, -0.35, 0.0, 1024), "tatami_border": (1.6, -0.2, 0.0, 512),
    "wood_floor": (1.4, -0.25, 0.0, 1024), "wood_dark": (1.6, -0.35, 0.0, 512),
    "wood_light": (1.4, -0.3, 0.0, 512), "ceiling_wood": (1.6, -0.3, 0.0, 512),
    "plaster": (1.3, -0.15, 0.0, 1024), "shoji_paper": (1.0, -0.2, 0.0, 512),
    "lacquer": (0.5, -0.25, 0.0, 512), "stone": (4.0, -0.3, 0.0, 1024),
    "ground": (4.5, -0.2, 0.0, 1024), "roof_tile": (5.0, -0.2, 0.0, 512),
    "iron": (2.0, -0.5, 0.65, 512), "brass": (0.8, -0.6, 0.85, 512),
    "cloth_indigo": (1.6, 0.1, 0.0, 512), "cloth_red": (1.6, 0.1, 0.0, 512),
    "ceramic": (0.6, -0.15, 0.0, 512), "bamboo": (1.5, -0.3, 0.0, 512),
}


def blur(a, k):
    for ax in (0, 1):
        a = sum(np.roll(a, i, ax) * w for i, w in zip(range(-k, k + 1), np.hanning(2 * k + 3)[1:-1])) / np.hanning(2 * k + 3)[1:-1].sum()
    return a


def pbr_maps(name, albedo):
    strength, rvar, metal, size = PBR[name]
    lum = albedo @ np.array([0.3, 0.6, 0.1]) / 255.0
    step = max(1, lum.shape[0] // size)
    if step > 1:
        lum = lum[::step, ::step]
    n = lum.shape[0]
    h = blur(lum, 1)
    h = h - blur(lum, 12)              # remove large colour blotches, keep relief
    scale = strength / max(h.std(), 0.02) * 0.09
    nx = -(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * scale
    ny = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * scale   # +Y up (glTF)
    nz = np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / L, ny / L, nz / L], -1) * 127.5 + 127.5
    rough = np.clip(MATERIALS[name][2] + rvar * h / max(h.std(), 0.02) * 0.15, 0.04, 1.0)
    step = max(1, n // 512)
    rough = rough[::step, ::step]
    mr = np.zeros(rough.shape + (3,))
    mr[..., 0] = 255
    mr[..., 1] = rough * 255
    mr[..., 2] = metal * 255
    return normal, mr


def generate(force=False):
    for name, (gen, _, _) in MATERIALS.items():
        path = os.path.join(TEXDIR, name + ".png")
        if force or not os.path.exists(path):
            img = np.clip(gen(), 0, 255)
            write_png(path, img.astype(np.uint8))
            if name in PBR:
                nm, mr = pbr_maps(name, img)
                write_png(os.path.join(TEXDIR, name + "_n.png"), np.clip(nm + 0.5, 0, 255).astype(np.uint8))
                write_png(os.path.join(TEXDIR, name + "_mr.png"), np.clip(mr, 0, 255).astype(np.uint8))
            print("texture", name)
