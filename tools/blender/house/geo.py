"""Tiny mesh builder: triangles with base UVs and own lightmap charts + atlas packer."""
import math
import random
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from textures import MATERIALS

V = Vector
UP = V((0, 0, 1))
I4 = Matrix.Identity(4)


def T(x, y, z, yaw=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")


class Chart:
    def __init__(self, bounds=None, weight=1.0, fill=None):
        self.x0 = self.y0 = 1e9
        self.x1 = self.y1 = -1e9
        if bounds:
            self.x0, self.y0, self.x1, self.y1 = bounds
        self.weight = weight
        self.fill = fill          # constant light value (unlit / emissive surfaces)
        self.rect = None

    def grow(self, pts):
        for x, y in pts:
            self.x0 = min(self.x0, x); self.x1 = max(self.x1, x)
            self.y0 = min(self.y0, y); self.y1 = max(self.y1, y)


class Atlas:
    PAD = 3

    def __init__(self, name, size=2048):
        self.name = name
        self.size = size
        self.charts = []
        self.keyed = {}

    def chart(self, key=None, **kw):
        if key is not None and key in self.keyed:
            return self.keyed[key]
        c = Chart(**kw)
        self.charts.append(c)
        if key is not None:
            self.keyed[key] = c
        return c

    def _try(self, density):
        S, P = self.size, self.PAD
        rects = []
        for c in self.charts:
            if c.x1 < c.x0:
                continue
            w = max(3, int(math.ceil((c.x1 - c.x0) * density * c.weight)))
            h = max(3, int(math.ceil((c.y1 - c.y0) * density * c.weight)))
            rot = h > w
            if rot:
                w, h = h, w
            if w > S - 2 * P:
                return None
            rects.append((h, w, rot, c))
        rects.sort(key=lambda r: (-r[0], -r[1]))
        # skyline packer (4 px columns)
        G = 4
        n = S // G
        sky = np.zeros(n, np.int32)
        out = []
        for h, w, rot, c in rects:
            cw = (w + P + G - 1) // G
            if cw > n:
                return None
            if cw == 1:
                tops = sky
            else:
                tops = np.lib.stride_tricks.sliding_window_view(sky, cw).max(axis=1)
            i = int(np.argmin(tops))
            y = int(tops[i])
            if y + h + P > S:
                return None
            sky[i:i + cw] = y + h + P
            out.append((c, i * G + 1, y + 1, w, h, rot))
        return out

    def pack(self):
        lo, hi = 2.0, 600.0
        best = self._try(lo)
        assert best is not None, "atlas %s cannot fit" % self.name
        for _ in range(14):
            mid = (lo + hi) / 2
            r = self._try(mid)
            if r is None:
                hi = mid
            else:
                lo, best = mid, r
        for c, x, y, w, h, rot in best:
            c.rect = (x, y, w, h, rot)
        self.density = lo
        used = sum(w * h for _, _, _, w, h, _ in best) / self.size ** 2
        print("atlas %s: %d charts, %.1f texels/m, %.0f%% used" % (self.name, len(best), lo, used * 100))

    def uv(self, c, p):
        x, y, w, h, rot = c.rect
        a = (p[0] - c.x0) / max(c.x1 - c.x0, 1e-9)
        b = (p[1] - c.y0) / max(c.y1 - c.y0, 1e-9)
        if rot:
            a, b = b, a
        return ((x + a * w) / self.size, (y + b * h) / self.size)


class Mesh:
    """Triangle soup for one object. Coordinates are in the object's local space."""

    def __init__(self, atlas, seed=1):
        self.atlas = atlas
        self.tris = []      # (p3, uv3, mat, chart, cc3, smooth_group)
        self.rng = random.Random(seed)
        self.M = I4
        self._grp = 0

    # ---- primitive faces ----
    def tri(self, p, uv, mat, chart, cc, grp=None):
        self.tris.append(([V(q) for q in p], uv, mat, chart, cc, grp))

    def face(self, pts, mat, n=None, uv0=None, key=None, cc=None, weight=1.0,
             grain=None, fill=None, off=None, grp=None):
        """Planar convex/concave polygon (>=3 points), local space."""
        M = self.M
        pts = [M @ V(p) for p in pts]
        nn = V((0, 0, 0))
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            nn += V(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if nn.length < 1e-12:
            return
        nn.normalize()
        if n is not None:
            ne = (M.to_3x3() @ V(n)).normalized()
            if nn.dot(ne) < 0:
                pts = pts[::-1]
                if uv0:
                    uv0 = uv0[::-1]
                if cc:
                    cc = cc[::-1]
                nn = -nn
        # basis for planar coords
        if abs(nn.z) > 0.7:
            a = V((1, 0, 0))
        else:
            a = V((-nn.y, nn.x, 0)).normalized()
        a = (a - nn * a.dot(nn)).normalized()
        b = nn.cross(a)
        if uv0 is None:
            tile = MATERIALS[mat][1]
            g = a
            if grain is not None:
                g = (M.to_3x3() @ V(grain)).normalized()
                if abs(g.dot(nn)) > 0.9:
                    g = a
                g = (g - nn * g.dot(nn)).normalized()
            h = nn.cross(g)
            ou, ov = off if off else (0.0, 0.0)
            uv0 = [(p.dot(g) / tile + ou, p.dot(h) / tile + ov) for p in pts]
        if cc is None:
            cc = [(p.dot(a), p.dot(b)) for p in pts]
        ch = self.atlas.chart(key, weight=weight, fill=fill)
        ch.grow(cc)
        if len(pts) == 3:
            idx = [(0, 1, 2)]
        elif len(pts) == 4:
            idx = [(0, 1, 2), (0, 2, 3)]
        else:
            flat = [V((p.dot(a), p.dot(b), 0)) for p in pts]
            idx = tessellate_polygon([flat])
        for t in idx:
            q = [pts[i] for i in t]
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(nn) < 0:
                t = (t[0], t[2], t[1])
                q = [pts[i] for i in t]
            self.tri(q, [uv0[i] for i in t], mat, ch, [cc[i] for i in t], grp)

    def bevel_box(self, c, s, mat, b, yaw=0.0, skip=(), grain=None):
        """Box with chamfered edges (joinery). skip drops whole sides."""
        R = Matrix.Rotation(math.radians(yaw), 3, "Z")
        C = V(c)
        h = [s[0] / 2, s[1] / 2, s[2] / 2]
        b = min(b, min(h) * 0.45)
        if grain is None:
            grain = [(1, 0, 0), (0, 1, 0), (0, 0, 1)][max(range(3), key=lambda i: s[i])]
        g = R @ V(grain)
        off = (self.rng.random(), self.rng.random())
        names = ("x", "y", "z")
        skipped = {(names.index(k[1]), 1 if k[0] == "+" else -1) for k in skip}

        def pt(sign, full):
            # corner vertex lying on the face of axis `full`
            return C + R @ V([sign[i] * (h[i] - (0 if i == full else b)) for i in range(3)])

        def put(pts, n):
            self.face(pts, mat, n=R @ V(n), grain=g, off=off)

        for ax in range(3):
            u, w = [i for i in range(3) if i != ax]
            for sg in (-1, 1):
                if (ax, sg) in skipped:
                    continue
                quad = []
                for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sign = [0, 0, 0]
                    sign[ax], sign[u], sign[w] = sg, su, sw
                    quad.append(pt(sign, ax))
                n = [0, 0, 0]; n[ax] = sg
                put(quad, n)
        for along in range(3):
            u, w = [i for i in range(3) if i != along]
            for su in (-1, 1):
                for sw in (-1, 1):
                    if (u, su) in skipped or (w, sw) in skipped:
                        continue
                    q = []
                    for sa, face_ax in ((-1, u), (1, u), (1, w), (-1, w)):
                        sign = [0, 0, 0]
                        sign[along], sign[u], sign[w] = sa, su, sw
                        p = pt(sign, face_ax)
                        # ends of a skipped side run flush to it
                        if (along, sa) in skipped:
                            p = p + R @ V([sa * b if i == along else 0 for i in range(3)])
                        q.append(p)
                    n = [0, 0, 0]; n[u], n[w] = su, sw
                    put(q, n)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    sign = (sx, sy, sz)
                    if any((i, sign[i]) in skipped for i in range(3)):
                        continue
                    put([pt(sign, 0), pt(sign, 1), pt(sign, 2)], sign)

    def box(self, c, s, mat, yaw=0.0, skip=(), weight=1.0, grain=None, faces=None):
        """Box centre c, size s. skip: any of '-x +x -y +y -z +z'."""
        cx, cy, cz = c
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        R = Matrix.Rotation(math.radians(yaw), 3, "Z")
        P = lambda i, j, k: V((cx, cy, cz)) + R @ V((i * hx, j * hy, k * hz))
        if grain is None:
            grain = [(1, 0, 0), (0, 1, 0), (0, 0, 1)][max(range(3), key=lambda i: s[i])]
        grain = R @ V(grain)
        off = (self.rng.random(), self.rng.random())
        F = {
            "-x": ([P(-1, -1, -1), P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1)], (-1, 0, 0)),
            "+x": ([P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1)], (1, 0, 0)),
            "-y": ([P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1)], (0, -1, 0)),
            "+y": ([P(-1, 1, -1), P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1)], (0, 1, 0)),
            "-z": ([P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), P(1, -1, -1)], (0, 0, -1)),
            "+z": ([P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1)], (0, 0, 1)),
        }
        for k, (pts, nrm) in F.items():
            if k in skip or (faces and k not in faces):
                continue
            self.face(pts, mat, n=R @ V(nrm), grain=grain, off=off, weight=weight)

    def revolve(self, loop, n, mat, centre=(0, 0, 0), sx=1.0, sy=1.0, j0=0, j1=None,
                caps=False, chart=None, rref=None, phase=0.0, fill=None, weight=1.0, smooth=True, cut=()):
        """loop: [(r, z, v)] counter-clockwise in the r-z plane."""
        j1 = n if j1 is None else j1
        rref = rref or max(p[0] for p in loop) or 0.01
        chart = chart or self.atlas.chart(weight=weight, fill=fill)
        tile = MATERIALS[mat][1]
        C = V(centre)
        self._grp += 1
        grp = self._grp if smooth else None
        M = self.M

        def P(i, j):
            r, z, _ = loop[i]
            a = phase + 2 * math.pi * (j % n) / n
            return M @ (C + V((r * math.cos(a) * sx, r * math.sin(a) * sy, z)))

        def cc(i, j, v=None):
            return (2 * math.pi * j / n * rref, loop[i][2] if v is None else v)

        m = len(loop)
        for i in range(m):
            k = (i + 1) % m
            a, b = loop[i], loop[k]
            if a[0] < 1e-9 and b[0] < 1e-9:
                continue
            # a cut edge (not part of the intact surface) samples a single line
            vb = a[2] if i in cut else None
            if k == 0 and vb is None:          # closing edge gets its own strip of chart
                vb = a[2] + math.hypot(a[0] - b[0], a[1] - b[1])
            for j in range(j0, j1):
                quad = [(i, j, None), (i, j + 1, None), (k, j + 1, vb), (k, j, vb)]
                pts = [P(q[0], q[1]) for q in quad]
                uv = [(2 * math.pi * q[1] / n * rref / tile, (loop[q[0]][2]) / tile) for q in quad]
                c = [cc(*q) for q in quad]
                chart.grow(c)
                for t in ((0, 1, 2), (0, 2, 3)):
                    if (pts[t[0]] - pts[t[1]]).length < 1e-9 or (pts[t[1]] - pts[t[2]]).length < 1e-9 \
                            or (pts[t[0]] - pts[t[2]]).length < 1e-9:
                        continue
                    self.tri([pts[x] for x in t], [uv[x] for x in t], mat, chart, [c[x] for x in t], grp)
        if caps:
            flat = [V((p[0], p[1], 0)) for p in loop]
            tris = tessellate_polygon([flat])
            for j, sign in ((j0, 1), (j1, -1)):
                for t in tris:
                    a, b, c_ = (loop[x] for x in t)
                    area = (b[0] - a[0]) * (c_[1] - a[1]) - (b[1] - a[1]) * (c_[0] - a[0])
                    # at the start angle a ccw (r,z) triangle already faces backwards
                    if (area > 0) != (sign > 0):
                        t = (t[0], t[2], t[1])
                    c = [cc(x, j) for x in t]
                    self.tri([P(x, j) for x in t], [(loop[x][0] / tile, loop[x][1] / tile) for x in t],
                             mat, chart, c, None)

    def lathe(self, centre, profile, n, mat, **kw):
        """Solid of revolution from an open profile [(r, z)] starting and ending on the axis."""
        v = 0.0
        loop = []
        for i, (r, z) in enumerate(profile):
            if i:
                v += math.hypot(r - profile[i - 1][0], z - profile[i - 1][1])
            loop.append((r, z, v))
        self.revolve(loop, n, mat, centre=centre, **kw)

    def cyl(self, centre, r, h, mat, n=10, r2=None, **kw):
        r2 = r if r2 is None else r2
        kw.setdefault("smooth", True)
        self.lathe(centre, [(0, 0), (r, 0), (r2, h), (0, h)], n, mat, **kw)

    def tube(self, path, radii, n, mat, caps=True, weight=1.0, smooth=True):
        path = [V(p) for p in path]
        if not isinstance(radii, (list, tuple)):
            radii = [radii] * len(path)
        M = self.M
        rings = []
        lens = [0.0]
        ref = V((0, 0, 1))
        d0 = (path[-1] - path[0]).normalized()
        if abs(d0.dot(ref)) > 0.9:
            ref = V((1, 0, 0))
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            a = ref.cross(d).normalized()
            b = d.cross(a)
            rings.append([M @ (p + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * radii[i])
                          for j in range(n)])
            if i:
                lens.append(lens[-1] + (p - path[i - 1]).length)
        ch = self.atlas.chart(weight=weight)
        tile = MATERIALS[mat][1]
        rref = max(radii)
        self._grp += 1
        grp = self._grp if smooth else None
        for i in range(len(path) - 1):
            for j in range(n):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                pts = [rings[a][b % n] for a, b in q]
                cc = [(2 * math.pi * b / n * rref, lens[a]) for a, b in q]
                uv = [(b / n * max(1, round(2 * math.pi * rref / tile)), lens[a] / tile) for a, b in q]
                ch.grow(cc)
                for t in ((0, 1, 2), (0, 2, 3)):
                    self.tri([pts[x] for x in t], [uv[x] for x in t], mat, ch, [cc[x] for x in t], grp)
        if caps:
            for idx, d in ((0, path[0] - path[1]), (len(path) - 1, path[-1] - path[-2])):
                ring = [self.M.inverted() @ p for p in rings[idx]]
                self.face(ring, mat, n=d.normalized(), weight=weight)

    # ---- output ----
    def to_object(self, name, origin=I4, collection=None):
        inv = origin.inverted()
        verts, faces, weld = [], [], {}
        for p, uv, mat, ch, cc, grp in self.tris:
            f = []
            for q in p:
                l = inv @ q
                if grp is None:
                    f.append(len(verts)); verts.append(l)
                else:
                    k = (grp, round(l.x, 5), round(l.y, 5), round(l.z, 5))
                    if k not in weld:
                        weld[k] = len(verts); verts.append(l)
                    f.append(weld[k])
            faces.append(f)
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in verts], [], faces)
        assert len(me.polygons) == len(faces), name
        names = sorted({t[2] for t in self.tris})
        for m in names:
            me.materials.append(material(m))
        me.polygons.foreach_set("material_index", np.array([names.index(t[2]) for t in self.tris], np.int32))
        smooth = np.array([t[5] is not None for t in self.tris], bool)
        me.polygons.foreach_set("use_smooth", smooth)
        a = me.uv_layers.new(name="UVMap")
        a.data.foreach_set("uv", np.array([c for t in self.tris for uv in t[1] for c in uv], np.float32))
        b = me.uv_layers.new(name="UVLight")
        b.data.foreach_set("uv", np.array([c for t in self.tris for p in t[4] for c in self.atlas.uv(t[3], p)], np.float32))
        me.uv_layers.active_index = 0
        if smooth.any():
            me.set_sharp_from_angle(angle=math.radians(42))
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.matrix_world = origin
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


EMISSIVE = {"lamp_paper": 2.0, "sky": 1.0}
TRANSLUCENT = {"shoji_paper": 0.9}          # alpha-blended
TWO_SIDED = {"foliage", "bamboo", "shoji_paper"}


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    import os
    from common import TEXDIR
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]

    def image(suffix, data=False):
        path = os.path.join(TEXDIR, name + suffix + ".png")
        if not os.path.exists(path):
            return None
        t = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(path, check_existing=True)
        if data:
            img.colorspace_settings.name = "Non-Color"
        img.pack()
        t.image = img
        return t

    tex = image("")
    b.inputs["Roughness"].default_value = MATERIALS[name][2]
    if name in EMISSIVE:
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        b.inputs["Specular IOR Level"].default_value = 0.0
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = EMISSIVE[name]
    else:
        nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    nm = image("_n", True)
    if nm:
        node = nt.nodes.new("ShaderNodeNormalMap")
        node.uv_map = "UVMap"
        nt.links.new(nm.outputs["Color"], node.inputs["Color"])
        nt.links.new(node.outputs["Normal"], b.inputs["Normal"])
    mr = image("_mr", True)
    if mr:
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(mr.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    if name in TRANSLUCENT:
        b.inputs["Alpha"].default_value = TRANSLUCENT[name]
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = name not in TWO_SIDED
    return m
