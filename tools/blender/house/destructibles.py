"""Breakable doors, screens and props. Every one has an intact mesh and a pre-fractured
set of closed pieces cut from exactly the same geometry (same base and lightmap UVs)."""
import math
import random
from mathutils import Vector, Matrix
from geo import Mesh, Atlas, T, V, I4
from textures import MATERIALS


# ---------------------------------------------------------------- polygons
def area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def clip_rect(poly, u0, u1, w0, w1):
    for axis, lim, sign in ((0, u0, 1), (0, u1, -1), (1, w0, 1), (1, w1, -1)):
        out = []
        for i in range(len(poly)):
            a, b = poly[i - 1], poly[i]
            da, db = sign * (a[axis] - lim), sign * (b[axis] - lim)
            if (da < 0) != (db < 0):
                t = da / (da - db)
                q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
                q[axis] = lim
                out.append(tuple(q))
            if db >= 0:
                out.append(tuple(b))
        poly = out
        if not poly:
            return []
    ded = []
    for p in poly:
        if not ded or abs(p[0] - ded[-1][0]) + abs(p[1] - ded[-1][1]) > 1e-6:
            ded.append(p)
    if len(ded) > 1 and abs(ded[0][0] - ded[-1][0]) + abs(ded[0][1] - ded[-1][1]) <= 1e-6:
        ded.pop()
    return ded if len(ded) >= 3 and area(ded) > 2e-6 else []


def cells(u0, u1, w0, w1, nu, nw, rng, jitter=0.22, jag=0.0, sub=4):
    """Partition of a rectangle into nu*nw irregular cells with shared (torn) edges."""
    du, dw = (u1 - u0) / nu, (w1 - w0) / nw
    pts = {}
    for i in range(nu + 1):
        for j in range(nw + 1):
            x = u0 + i * du + (rng.uniform(-jitter, jitter) * du if 0 < i < nu else 0)
            y = w0 + j * dw + (rng.uniform(-jitter, jitter) * dw if 0 < j < nw else 0)
            pts[i, j] = (x, y)
    edges = {}

    def edge(a, b):
        key = (min(a, b), max(a, b))
        if key not in edges:
            p, q = pts[key[0]], pts[key[1]]
            seq = [p]
            border = (key[0][0] == key[1][0] and key[0][0] in (0, nu)) or (key[0][1] == key[1][1] and key[0][1] in (0, nw))
            if jag and not border:
                nx, ny = -(q[1] - p[1]), q[0] - p[0]
                L = math.hypot(nx, ny) or 1
                for k in range(1, sub):
                    t = k / sub
                    o = rng.uniform(-jag, jag)
                    seq.append((p[0] + (q[0] - p[0]) * t + nx / L * o, p[1] + (q[1] - p[1]) * t + ny / L * o))
            seq.append(q)
            edges[key] = seq
        s = edges[key]
        return s if a == key[0] else s[::-1]

    out = []
    for i in range(nu):
        for j in range(nw):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            poly = []
            for k in range(4):
                poly += edge(c[k], c[(k + 1) % 4])[:-1]
            out.append(poly)
    return out


# ---------------------------------------------------------------- parts
class Prism:
    """A polygon in the local (u, w) plane of `frame`, extruded along local y from d0 to d1."""

    def __init__(self, atlas, u0, u1, w0, w1, d0, d1, mat, frame=I4, uvf=None, weight=1.0, outer_fill=None):
        self.r = (u0, u1, w0, w1)
        self.d = (d0, d1)
        self.mat = mat
        self.frame = frame
        self.uvf = uvf
        self.front = atlas.chart(bounds=(u0, w0, u1, w1), weight=weight)
        self.back = atlas.chart(bounds=(u0, w0, u1, w1), weight=weight, fill=outer_fill)
        self.side = [atlas.chart(bounds=(u0, d0, u1, d1) if k % 2 == 0 else (w0, d0, w1, d1), weight=weight * 0.7)
                     for k in range(4)]

    def emit(self, mesh, poly=None):
        u0, u1, w0, w1 = self.r
        d0, d1 = self.d
        if poly is None:
            poly = [(u0, w0), (u1, w0), (u1, w1), (u0, w1)]
        tile = MATERIALS[self.mat][1]
        long_w = (w1 - w0) > (u1 - u0)
        F = mesh.M @ self.frame
        R = F.to_3x3()

        def uv(p, back):
            if self.uvf:
                return self.uvf(p[0], p[1], back)
            a, b = (p[1], p[0]) if long_w else (p[0], p[1])
            return (a / tile, b / tile)

        def put(pts3, nrm, uvs, ch, cc):
            q = [F @ V(p) for p in pts3]
            n = R @ V(nrm)
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0:
                q = [q[0], q[2], q[1]]; uvs = [uvs[0], uvs[2], uvs[1]]; cc = [cc[0], cc[2], cc[1]]
            mesh.tri(q, uvs, self.mat, ch, cc)

        from mathutils.geometry import tessellate_polygon
        if area(poly) < 0:
            poly = poly[::-1]
        for t in tessellate_polygon([[V((p[0], p[1], 0)) for p in poly]]):
            a, b, c = (poly[i] for i in t)
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                a, c = c, a
            for d, ch, back in ((d0, self.front, False), (d1, self.back, True)):
                pts = [(p[0], d, p[1]) for p in (a, b, c)]
                put(pts, (0, 1 if back else -1, 0), [uv(p, back) for p in (a, b, c)], ch, [a, b, c])
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            nrm = (b[1] - a[1], 0, -(b[0] - a[0]))
            side = None
            for k, (ax, val) in enumerate(((1, w0), (0, u1), (1, w1), (0, u0))):
                if abs(a[ax] - val) < 1e-6 and abs(b[ax] - val) < 1e-6:
                    side = k
            if side is None:
                ch = self.front
                cc4 = [a, b, b, a]
            else:
                ch = self.side[side]
                ax = 0 if side % 2 == 0 else 1
                cc4 = [(a[ax], d0), (b[ax], d0), (b[ax], d1), (a[ax], d1)]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            uv4 = [(0, d0 / tile), (L / tile, d0 / tile), (L / tile, d1 / tile), (0, d1 / tile)]
            p4 = [(a[0], d0, a[1]), (b[0], d0, b[1]), (b[0], d1, b[1]), (a[0], d1, a[1])]
            for t in ((0, 1, 2), (0, 2, 3)):
                put([p4[x] for x in t], nrm, [uv4[x] for x in t], ch, [cc4[x] for x in t])

    def clip(self, cell):
        return clip_rect(cell, *self.r)


class Shell:
    """Hollow revolved vessel: outer profile [(r,z)] bottom->top, wall thickness th."""

    def __init__(self, atlas, profile, th, n, mat, centre=(0, 0, 0)):
        self.n, self.mat, self.centre = n, mat, centre
        v = 0
        self.O, self.I = [], []
        for i, (r, z) in enumerate(profile):
            if i:
                v += math.hypot(r - profile[i - 1][0], z - profile[i - 1][1])
            self.O.append((r, z, v))
        m = len(profile) - 1
        v2 = v + th
        iv = [0] * (m + 1)
        for i in range(m, -1, -1):
            r, z = profile[i]
            if i < m:
                v2 += math.hypot(r - profile[i + 1][0], z - profile[i + 1][1])
            iv[i] = v2
        for i, (r, z) in enumerate(profile):
            self.I.append((r - th, z + (th if i == 0 else 0), iv[i]))
        self.axis_o = (0, profile[0][1], -self.O[0][0])
        self.axis_i = (0, profile[0][1] + th, iv[0] + self.I[0][0])
        self.chart = atlas.chart()
        self.rref = max(r for r, _ in profile)
        self.m = m

    def emit(self, mesh, j0=0, j1=None, k0=0, k1=None, caps=False):
        k1 = self.m if k1 is None else k1
        O = self.O[k0:k1 + 1]
        I = self.I[k0:k1 + 1][::-1]
        loop = ([self.axis_o] + O + I + [self.axis_i]) if k0 == 0 else O + I
        cut = set()
        if k1 < self.m:
            cut.add((1 if k0 == 0 else 0) + len(O) - 1)
        if k0 > 0:
            cut.add(len(loop) - 1)
        mesh.revolve(loop, self.n, self.mat, centre=self.centre, j0=j0, j1=j1, caps=caps,
                     chart=self.chart, rref=self.rref, cut=cut)


class Item:
    def __init__(self, name, kind, matrix, size, atlas):
        self.name, self.kind, self.matrix, self.size, self.atlas = name, kind, matrix, size, atlas
        self.intact = []       # callables(mesh)
        self.pieces = []       # list of lists of callables(mesh)

    def add(self, part):
        self.intact.append(lambda m, p=part: p.emit(m))
        return part

    def piece(self, fragments):
        if fragments:
            self.pieces.append(fragments)

    def cut(self, parts, cellist):
        """One piece per cell: every part clipped by the cell."""
        for cell in cellist:
            frags = []
            for p in parts:
                poly = p.clip(cell)
                if poly:
                    frags.append(lambda m, p=p, poly=poly: p.emit(m, poly))
            self.piece(frags)

    def mesh(self):
        """Emit all geometry (registers lightmap charts); call before atlas.pack()."""
        m = Mesh(self.atlas)
        for f in self.intact:
            f(m)
        self._meshes = [m]
        for frags in self.pieces:
            pm = Mesh(self.atlas)
            for f in frags:
                f(pm)
            self._meshes.append(pm)

    def build(self, collection=None):
        # meshes are authored in item-local space
        ob = _object(self._meshes[0], self.name, I4, self.matrix, collection)
        pieces = []
        for i, pm in enumerate(self._meshes[1:]):
            pts = [p for t in pm.tris for p in t[0]]
            lo = Vector([min(p[k] for p in pts) for k in range(3)])
            hi = Vector([max(p[k] for p in pts) for k in range(3)])
            c = (lo + hi) / 2
            name = "%s__frac_%02d" % (self.name, i)
            pieces.append(_object(pm, name, Matrix.Translation(c), self.matrix, collection))
        return ob, pieces


def _object(mesh, name, local_origin, world, collection):
    ob = mesh.to_object(name, local_origin, collection)
    ob.matrix_world = world @ local_origin
    return ob


# ---------------------------------------------------------------- shoji / fusuma
DH = 2.0


def shoji(atlas, name, matrix, W, seed):
    rng = random.Random(seed)
    it = Item(name, "shoji", matrix, (W, DH, 0.034), atlas)
    h = W / 2
    st = 0.035
    iu0, iu1 = -h + st, h - st
    A = lambda *a, **k: it.add(Prism(atlas, *a, **k))
    wood = [A(-h, iu0, 0, DH, -0.017, 0.017, "wood_light"), A(iu1, h, 0, DH, -0.017, 0.017, "wood_light"),
            A(iu0, iu1, 0, 0.07, -0.017, 0.017, "wood_light"), A(iu0, iu1, 0.50, 0.535, -0.015, 0.015, "wood_light"),
            A(iu0, iu1, DH - 0.045, DH, -0.017, 0.017, "wood_light")]
    board = A(iu0, iu1, 0.07, 0.50, -0.006, 0.008, "wood_dark")
    paper = A(iu0, iu1, 0.535, DH - 0.045, 0.004, 0.007, "shoji_paper", outer_fill=None)
    w0, w1 = 0.535, DH - 0.045
    nh = 9
    t = 0.012
    levels = [w0 + (w1 - w0) * i / (nh + 1) for i in range(1, nh + 1)]
    for z in levels:
        wood.append(A(iu0, iu1, z - t / 2, z + t / 2, -0.009, 0.004, "wood_light"))
    gaps = [w0] + [v for z in levels for v in (z - t / 2, z + t / 2)] + [w1]
    nv = 4
    for i in range(1, nv + 1):
        x = iu0 + (iu1 - iu0) * i / (nv + 1)
        for a, b in zip(gaps[::2], gaps[1::2]):
            wood.append(A(x - t / 2, x + t / 2, a, b, -0.008, 0.004, "wood_light"))
    # fracture: broken lattice clumps, torn paper shards, split kick board
    it.cut(wood, cells(-h, h, 0, DH, 3, 4, rng, jitter=0.2))
    it.cut([paper], cells(iu0, iu1, w0, w1, 3, 3, rng, jitter=0.25, jag=0.022, sub=5))
    it.cut([board], cells(iu0, iu1, 0.07, 0.50, 2, 1, rng, jitter=0.3, jag=0.02, sub=4))
    return it


def fusuma(atlas, name, matrix, W, seed, slot):
    rng = random.Random(seed)
    it = Item(name, "fusuma", matrix, (W, DH, 0.04), atlas)
    h = W / 2
    f = 0.024
    A = lambda *a, **k: it.add(Prism(atlas, *a, **k))

    def uvf(u, w, back):
        a = (u + h) / W
        if back:
            a = 1 - a
        return ((slot % 4 + a) * 0.25, w / DH)

    st = [A(-h, -h + f, 0, DH, -0.02, 0.02, "lacquer"), A(h - f, h, 0, DH, -0.02, 0.02, "lacquer")]
    rails = [A(-h + f, h - f, 0, f, -0.02, 0.02, "lacquer"), A(-h + f, h - f, DH - f, DH, -0.02, 0.02, "lacquer")]
    core = A(-h + f, h - f, f, DH - f, -0.014, 0.014, "fusuma_paint", uvf=uvf)
    hx = (h - 0.11) * (1 if slot % 2 else -1)
    handle = [A(hx - 0.028, hx + 0.028, 0.80, 0.92, -0.018, -0.014, "brass"),
              A(hx - 0.028, hx + 0.028, 0.80, 0.92, 0.014, 0.018, "brass")]
    paint = cells(-h + f, h - f, f, DH - f, 3, 4, rng, jitter=0.25, jag=0.03, sub=5)
    for cell in paint:
        frags = []
        poly = core.clip(cell)
        if poly:
            frags.append(lambda m, p=core, poly=poly: p.emit(m, poly))
        it.piece(frags)
    # handles ride along with the shard behind them
    def inside(pt, poly):
        c = False
        for i in range(len(poly)):
            a, b = poly[i - 1], poly[i]
            if (a[1] > pt[1]) != (b[1] > pt[1]) and pt[0] < a[0] + (pt[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]):
                c = not c
        return c
    n = 0
    for cell in paint:
        if core.clip(cell):
            if inside((hx, 0.86), cell):
                for p in handle:
                    it.pieces[n].append(lambda m, p=p: p.emit(m))
                break
            n += 1
    for p in st:
        it.cut([p], cells(p.r[0], p.r[1], 0, DH, 1, 3, rng, jitter=0.25))
    for p in rails:
        it.piece([lambda m, p=p: p.emit(m)])
    return it


def byobu(atlas, name, matrix, seed, panels=6, pw=0.44, ph=1.55):
    rng = random.Random(seed)
    it = Item(name, "screen", matrix, (0, ph, 0), atlas)
    ang = 24.0
    cx = pw * math.cos(math.radians(ang))
    x = -cx * panels / 2
    y = -pw * math.sin(math.radians(ang)) / 2
    f = 0.022
    for i in range(panels):
        a = ang if i % 2 == 0 else -ang
        dx, dy = cx, pw * math.sin(math.radians(a))
        fr = Matrix.Translation((x + dx / 2, y + dy / 2, 0)) @ Matrix.Rotation(math.radians(a), 4, "Z")
        x += dx; y += dy
        h = pw / 2 - 0.003

        def uvf(u, w, back, i=i, h=h):
            s = (u + h) / (2 * h)
            if back:
                return ((i + 1 - s) / panels, w / ph)
            return ((i + s) / panels, w / ph)

        A = lambda *a_, **k: it.add(Prism(atlas, *a_, frame=fr, **k))
        parts = [A(-h, -h + f, 0.0, ph, -0.014, 0.014, "lacquer"), A(h - f, h, 0.0, ph, -0.014, 0.014, "lacquer"),
                 A(-h + f, h - f, 0.05, 0.05 + f, -0.014, 0.014, "lacquer"), A(-h + f, h - f, ph - f, ph, -0.014, 0.014, "lacquer"),
                 A(-h + f, h - f, 0.05 + f, ph - f, -0.009, 0.009, "screen_paint", uvf=uvf)]
        it.cut(parts, cells(-h, h, 0.0, ph, 1, 3, rng, jitter=0.3, jag=0.0))
    it.size = (cx * panels, ph, pw * math.sin(math.radians(ang)) + 0.03)
    return it


# ---------------------------------------------------------------- props
def _flat(z):
    """Frame for horizontal boards: u->x, w->y, extrusion->z."""
    return Matrix.Translation((0, 0, z)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def low_table(atlas, name, matrix, seed, L=1.1, D=0.66, H=0.34, mat="lacquer"):
    rng = random.Random(seed)
    it = Item(name, "table", matrix, (L, H, D), atlas)
    tt = 0.045
    bw = D / 3
    for k in range(3):
        p = it.add(Prism(atlas, -L / 2, L / 2, -D / 2 + k * bw, -D / 2 + (k + 1) * bw, H - tt, H, mat, frame=_flat(0)))
        it.cut([p], cells(*p.r, 4, 1, rng, jitter=0.3, jag=0.012))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (L / 2 - 0.08), sy * (D / 2 - 0.08)
            p = it.add(Prism(atlas, x - 0.03, x + 0.03, 0, H - tt, y - 0.03, y + 0.03, mat))
            it.piece([lambda m, p=p: p.emit(m)])
    for sy in (-1, 1):
        y = sy * (D / 2 - 0.08)
        p = it.add(Prism(atlas, -L / 2 + 0.11, L / 2 - 0.11, H - tt - 0.07, H - tt, y - 0.012, y + 0.012, mat))
        it.cut([p], cells(*p.r, 2, 1, rng, jitter=0.3))
    for sx in (-1, 1):
        x = sx * (L / 2 - 0.08)
        fr = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
        p = it.add(Prism(atlas, -D / 2 + 0.11, D / 2 - 0.11, H - tt - 0.07, H - tt, -0.012, 0.012, mat, frame=fr))
        it.piece([lambda m, p=p: p.emit(m)])
    return it


def andon(atlas, name, matrix, seed, H=0.78, S=0.30):
    rng = random.Random(seed)
    it = Item(name, "andon", matrix, (S, H, S), atlas)
    h = S / 2
    base = it.add(Prism(atlas, -h - 0.02, h + 0.02, -h - 0.02, h + 0.02, 0, 0.05, "wood_dark", frame=_flat(0)))
    it.cut([base], cells(*base.r, 2, 1, rng, jitter=0.25, jag=0.015))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (h - 0.012), sy * (h - 0.012)
            p = it.add(Prism(atlas, x - 0.012, x + 0.012, 0.05, H, y - 0.012, y + 0.012, "wood_dark"))
            it.cut([p], cells(*p.r, 1, 2, rng, jitter=0.3))
    for k in range(4):
        fr = Matrix.Rotation(math.pi / 2 * k, 4, "Z") @ Matrix.Translation((0, -h + 0.012, 0))
        for w0 in (0.16, H - 0.07):
            p = it.add(Prism(atlas, -h + 0.024, h - 0.024, w0, w0 + 0.022, -0.008, 0.008, "wood_dark", frame=fr))
            if w0 > 0.3:
                it.piece([lambda m, p=p: p.emit(m)])
            else:
                low = p
        paper = it.add(Prism(atlas, -h + 0.024, h - 0.024, 0.182, H - 0.07, -0.002, 0.002, "lamp_paper", frame=fr,
                             uvf=lambda u, w, back, H=H: ((u + h) / S, (w - 0.18) / (H - 0.25))))
        for ch in (paper.front, paper.back):
            ch.fill = 0.0
        for ch in paper.side:
            ch.fill = 0.0
        cl = cells(*paper.r, 1, 2, rng, jitter=0.25, jag=0.02)
        it.cut([paper], cl[:1])
        it.cut([paper], cl[1:])
        it.pieces[-1].append(lambda m, p=low: p.emit(m))
    return it


def vessel(atlas, name, matrix, seed, profile, th=0.014, mat="ceramic", n=12, kind="vase"):
    it = Item(name, kind, matrix, (2 * max(r for r, _ in profile), profile[-1][1], 2 * max(r for r, _ in profile)), atlas)
    sh = Shell(atlas, profile, th, n, mat)
    it.intact.append(lambda m: sh.emit(m))
    m_ = sh.m
    cutsets = [[0, 2, max(3, m_ - 2), m_], [0, 3, max(4, m_ - 1), m_]]
    sect = 4
    step = n // sect
    for s in range(sect):
        ks = cutsets[s % 2]
        for b in range(3):
            if ks[b + 1] > ks[b]:
                it.piece([lambda m, s=s, a=ks[b], c=ks[b + 1]: sh.emit(m, s * step, (s + 1) * step, a, c, True)])
    return it


VASE = [(0.075, 0), (0.12, 0.06), (0.15, 0.17), (0.13, 0.28), (0.065, 0.37), (0.055, 0.43), (0.085, 0.47)]
JAR = [(0.14, 0), (0.22, 0.10), (0.25, 0.26), (0.22, 0.42), (0.14, 0.50), (0.14, 0.54), (0.17, 0.56)]
BOTTLE = [(0.05, 0), (0.075, 0.04), (0.08, 0.11), (0.06, 0.17), (0.022, 0.22), (0.022, 0.28), (0.032, 0.30)]
