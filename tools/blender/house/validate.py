"""Re-import the exported files into an empty scene and check the delivery."""
import json, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import common as C

FILES = ("house_static.glb", "doors.glb", "props.glb")
FAIL = []


def check(ok, msg):
    print(("  ok    " if ok else "  FAIL  ") + msg)
    if not ok:
        FAIL.append(msg)


def glb_json(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + n])
    return j, data[20 + n + 8:]


def check_gltf():
    print("glTF structure")
    materials = set()
    for fn in FILES:
        j, blob = glb_json(os.path.join(C.OUT, fn))
        prims = [p for m in j["meshes"] for p in m["primitives"]]
        for attr in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0", "TEXCOORD_1"):
            check(all(attr in p["attributes"] for p in prims), "%s: %s on all %d primitives" % (fn, attr, len(prims)))
        check(all(p.get("mode", 4) == 4 and "indices" in p for p in prims), "%s: indexed triangle lists" % fn)
        materials |= {m["name"] for m in j["materials"]}
        sizes = []
        for im in j.get("images", []):
            bv = j["bufferViews"][im["bufferView"]]
            off = bv.get("byteOffset", 0)
            head = blob[off:off + 24]
            sizes.append(max(struct.unpack(">II", head[16:24])))
            assert head[:4] == b"\x89PNG"
        check(sizes and max(sizes) <= 2048, "%s: %d embedded PNGs, largest %d px" % (fn, len(sizes), max(sizes)))
        by = {m["name"]: m for m in j["materials"]}
        if "shoji_paper" in by:
            check(by["shoji_paper"].get("alphaMode") == "BLEND", "%s: shoji_paper is alphaMode BLEND" % fn)
        for name in ("tatami", "wood_floor", "plaster", "shoji_paper", "lacquer", "stone"):
            if name in by:
                m = by[name]
                check("normalTexture" in m and "metallicRoughnessTexture" in m["pbrMetallicRoughness"],
                      "%s: %s has normal + metallic-roughness maps" % (fn, name))
    check(len(materials) <= 40, "%d distinct materials over all files (limit 40)" % len(materials))


def tri_data(o):
    me = o.data
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    M = np.array(o.matrix_world)
    co = co @ M[:3, :3].T + M[:3, 3]
    idx = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", idx)
    loops = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("loops", loops)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers[1].data.foreach_get("uv", uv)
    return co[idx].reshape(-1, 3, 3), uv.reshape(-1, 2)[loops].reshape(-1, 3, 2)


def volume(t):
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6)


def closed(t):
    """Every directed edge is matched by its reverse (vertices welded by position)."""
    ids, edges = {}, {}
    for tri in t:
        v = [ids.setdefault(tuple(np.round(p, 4)), len(ids)) for p in tri]
        for a, b in ((v[0], v[1]), (v[1], v[2]), (v[2], v[0])):
            if a == b:
                continue
            key, s = ((a, b), 1) if a < b else ((b, a), -1)
            edges[key] = edges.get(key, 0) + s
    return sum(1 for s in edges.values() if s)


def overlaps(uvs, size=2048):
    """Rasterise lightmap triangles; count texel centres strictly inside two of them."""
    hit = np.zeros((size, size), np.uint16)
    p = uvs * size
    for t in p:
        (ax, ay), (bx, by), (cx, cy) = t
        d = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(d) < 1e-6:
            continue
        x0, x1 = int(t[:, 0].min()), int(math.ceil(t[:, 0].max()))
        y0, y1 = int(t[:, 1].min()), int(math.ceil(t[:, 1].max()))
        X = np.arange(x0, x1) + 0.5
        Y = (np.arange(y0, y1) + 0.5)[:, None]
        w0 = ((bx - X) * (cy - Y) - (by - Y) * (cx - X)) / d
        w1 = ((cx - X) * (ay - Y) - (cy - Y) * (ax - X)) / d
        hit[y0:y1, x0:x1] += ((w0 > 1e-4) & (w1 > 1e-4) & (1 - w0 - w1 > 1e-4)).astype(np.uint16)
    return int((hit > 1).sum()), int((hit > 0).sum())


def box_dist(p, box):
    """Horizontal distance from point p (x, z) to a yawed box (glTF space)."""
    cx, _, cz = box["center"]
    a = math.radians(box["yaw_deg"])
    dx, dz = p[0] - cx, p[2] - cz
    lx = dx * math.cos(a) - dz * math.sin(a)
    lz = dx * math.sin(a) + dz * math.cos(a)
    hx, _, hz = box["half_extents"]
    return math.hypot(max(abs(lx) - hx, 0), max(abs(lz) - hz, 0))


def run():
    del FAIL[:]
    check_gltf()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    groups = {}
    for fn in FILES:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(C.OUT, fn))
        groups[fn] = {o.name: o for o in set(bpy.data.objects) - before if o.type == "MESH"}
    info = json.load(open(os.path.join(C.OUT, "house.json")))
    bpy.context.view_layer.update()

    print("counts")
    data = {}
    for fn, obs in groups.items():
        data[fn] = {n: tri_data(o) for n, o in obs.items()}
        whole = sum(len(t[0]) for n, t in data[fn].items() if "__frac_" not in n)
        frac = sum(len(t[0]) for n, t in data[fn].items() if "__frac_" in n)
        print("        %-18s %7d triangles intact, %6d in fracture pieces, %d nodes" % (fn, whole, frac, len(obs)))
        if fn == "house_static.glb":
            check(whole <= 500000, "static %d triangles <= 500000" % whole)

    print("lightmap UVs")
    st = data["house_static.glb"]
    sets = {"interior": [st["static_interior"]], "exterior": [st["static_exterior"], st["sky"]],
            "doors": [t for n, t in data["doors.glb"].items() if "__frac_" not in n],
            "props": [t for n, t in data["props.glb"].items() if "__frac_" not in n]}
    for name, parts in sets.items():
        uv = np.concatenate([p[1] for p in parts])
        n, used = overlaps(uv)
        check(uv.min() >= 0 and uv.max() <= 1, "%s: UVs inside 0..1" % name)
        check(n == 0, "%s: %d overlapping texels of %d covered" % (name, n, used))
        check(os.path.exists(os.path.join(C.OUT, "lightmap_%s.png" % name)), "lightmap_%s.png exists" % name)

    print("doors, props and fracture sets")
    check(len(info["doors"]) >= 10, "%d doors (>= 10)" % len(info["doors"]))
    counts, worst_vol, worst_box, open_pieces, problems = [], 0.0, 0.0, 0, []
    for key, fn in (("doors", "doors.glb"), ("props", "props.glb")):
        for e in info[key]:
            names = e["fracture_nodes"]
            if e["node"] not in groups[fn] or any(n not in groups[fn] for n in names):
                problems.append(e["name"] + " missing nodes")
                continue
            extra = [n for n in groups[fn] if n.startswith(e["node"] + "__frac_") and n not in names]
            if extra:
                problems.append(e["name"] + " unlisted pieces")
            whole = data[fn][e["node"]][0]
            pieces = [data[fn][n][0] for n in names]
            counts.append(len(names))
            v = volume(whole)
            worst_vol = max(worst_vol, abs(sum(volume(p) for p in pieces) - v) / v)
            allp = np.concatenate(pieces).reshape(-1, 3)
            w = whole.reshape(-1, 3)
            worst_box = max(worst_box, np.abs(allp.min(0) - w.min(0)).max(), np.abs(allp.max(0) - w.max(0)).max())
            bad = sum(1 for p in pieces if closed(p) or volume(p) <= 0)
            if bad:
                problems.append("%s: %d open/inverted pieces" % (e["name"], bad))
            open_pieces += bad
            # node origin at base centre
            lo = w.min(0)
            pos = e["position"]
            if abs(lo[2] - pos[1]) > 0.02:
                problems.append("%s origin not at base (%.3f)" % (e["name"], lo[2] - pos[1]))
    check(not problems, "node names, closed pieces, base origins: %s" % (problems[:8] or "no problems"))
    check(min(counts) >= 10 and max(counts) <= 24, "pieces per object %d..%d (10..24)" % (min(counts), max(counts)))
    check(worst_vol < 2e-3, "pieces volume vs intact, worst relative error %.2e" % worst_vol)
    check(worst_box < 2e-3, "pieces bounds vs intact, worst error %.2e m" % worst_box)

    print("spawns (capsule radius 0.4 m)")
    boxes = list(info["collision"]) + [dict(d["collision"], name=d["name"]) for d in info["doors"]]
    boxes += [dict(p["collision"], name=p["name"]) for p in info["props"] if p["blocks_movement"]]
    pts = [("player", info["spawns"]["player"]), ("enemy", info["spawns"]["enemy"])]
    pts += [("extra%d" % i, s) for i, s in enumerate(info["spawns"]["extra"])]
    for name, s in pts:
        p = s["position"]
        d, nearest = min((box_dist(p, b), b["name"]) for b in boxes
                         if b["center"][1] + b["half_extents"][1] > 0.05 and b["center"][1] - b["half_extents"][1] < 1.8)
        check(d > 0.4, "%s at %s: nearest box %.2f m (%s)" % (name, p, d, nearest))

    print("RESULT:", "PASS" if not FAIL else "%d FAILURES" % len(FAIL))
    return not FAIL


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
