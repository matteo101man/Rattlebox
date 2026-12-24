"""Build all geometry, export the three glbs (+ work .blend) and house.json."""
import importlib, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import common, textures, geo, arch, garden, destructibles as D
from lights import ANDON, LIGHTS
from geo import T

c_ = common


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def gl(p):
    """Blender (Z-up) point -> glTF (Y-up)."""
    return [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]


def quat(yaw):
    a = math.radians(yaw) / 2
    return [0.0, round(math.sin(a), 6), 0.0, round(math.cos(a), 6)]


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def export(col, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=False, export_texcoords=True, export_normals=True, export_tangents=True,
                              export_materials="EXPORT", export_image_format="AUTO", export_extras=True,
                              export_cameras=False, export_lights=False, export_animations=False)


# prop placement: (kind, name, x, y, z, yaw)
SCREENS = [("screen_nw", -5.85, 4.22, 30, 6), ("screen_e", 6.5, 0.2, 90, 6), ("screen_tea", -5.1, 8.2, 0, 6)]


def make_props(atlas):
    items = []
    for i, (x, y) in enumerate(ANDON):
        items.append(D.andon(atlas, "andon_%d" % i, T(x, y, 0, 8 * (i % 3) - 8), 100 + i))
    for i, (name, x, y, yaw, n) in enumerate(SCREENS):
        items.append(D.byobu(atlas, name, T(x, y, 0, yaw), 200 + i, panels=n))
    for name, x, y, yaw in (("table_w", -5.85, 1.95, 90), ("table_ne", 4.75, 3.45, -5), ("table_tea", -3.5, 7.02, 0)):
        items.append(D.low_table(atlas, name, T(x, y, 0, yaw), len(items)))
    for name, x, y, z, prof, kw in (
            ("vase_toko", 1.65, 5.48, 0.14, D.VASE, {}),
            ("vase_shelf", 4.75, 5.68, 1.265, D.BOTTLE, dict(th=0.007, kind="bottle")),
            ("jar_se", 6.45, -3.0, 0.0, D.JAR, dict(th=0.02, mat="stone", kind="jar")),
            ("jar_engawa", 8.45, -6.35, -0.004, D.JAR, dict(th=0.02, kind="jar")),
            ("bottle_table", -5.85, 2.2, 0.34, D.BOTTLE, dict(th=0.007, kind="bottle")),
            ("bottle_tea", -3.2, 7.05, 0.34, D.BOTTLE, dict(th=0.007, mat="lacquer", kind="bottle"))):
        items.append(D.vessel(atlas, name, T(x, y, z), len(items), prof, **kw))
    return items


def write_json(info):
    spawn = lambda x, y, yaw: {"position": gl((x, y, 0.0)), "yaw_deg": yaw, "forward": gl((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0))}
    box = lambda x0, x1, y0, y1, z0, z1: {"min": [x0, z0, -y1], "max": [x1, z1, -y0]}
    data = {
        "format": 1,
        "units": "metres", "up": "+Y", "yaw_convention": "degrees about +Y; yaw 0 faces +X",
        "files": {"static": "house_static.glb", "doors": "doors.glb", "props": "props.glb"},
        "lightmaps": {
            "uv_set": "TEXCOORD_1",
            "content": "indirect (bounced) light from lamps, moon and sky, plus direct sky-dome light. NO direct lamp or moon light: draw those in real time",
            "files": ["lightmap_interior.png", "lightmap_exterior.png", "lightmap_doors.png", "lightmap_props.png"],
            "assignment": "glTF node extras.lightmap (also listed per door/prop)",
            "static_nodes": {"static_interior": "lightmap_interior.png", "static_exterior": "lightmap_exterior.png", "sky": "lightmap_exterior.png"},
            "range": c_.LM_RANGE, "gamma": c_.LM_GAMMA,
            "decode": "L = pow(texel_rgb/255, gamma) * range (linear; texture must be sampled as non-sRGB)",
            "apply": "out_linear = albedo_linear * (1 - metallic) * L + realtime_direct + emissive",
            "fracture_pieces": "pieces reuse the intact object's region of the same lightmap",
        },
        "lighting_model": {
            "point": "E = intensity_w_per_sr / d^2 (window to 0 at range_m); Lambert out = albedo/pi * E * NdotL",
            "directional": "E = irradiance_w_per_m2; Lambert out = albedo/pi * E * NdotL",
            "note": "candela/lux values are the same figures times 683 lm/W (KHR_lights_punctual convention). Previews use exposure 1, no tone mapping.",
        },
        "materials": {
            "emissive": ["lamp_paper", "sky"], "unlit_recommended": ["sky"],
            "translucent": {"shoji_paper": "alphaMode BLEND, alpha 0.9, double sided; add back-face light transmission of about 0.3 if supported"},
            "double_sided": sorted(geo.TWO_SIDED),
            "no_shadow_casting": ["lamp_paper", "sky"],
        },
        "spawns": {"player": spawn(-3.0, -0.4, 0), "enemy": spawn(3.0, 0.4, 180),
                   "extra": [spawn(0.0, -3.0, 90), spawn(0.0, 2.8, -90), spawn(-4.0, 2.6, -30), spawn(4.2, -2.4, 150)]},
        "camera_bounds": {"main": box(-6.75, 6.75, -4.75, 4.75, 0.3, 3.0),
                          "extra": [box(-7.0, 8.8, -6.7, -5.1, 0.3, 2.6), box(7.2, 8.8, -5.1, 5.7, 0.3, 2.6),
                                    box(-10.95, -7.25, -4.75, 4.75, 0.3, 3.0), box(-6.75, -0.75, 5.25, 8.35, 0.3, 3.0)]},
        "arena_floor_y": 0.0, "garden_floor_y": garden.GZ,
    }
    data.update(info)
    with open(os.path.join(c_.OUT, "house.json"), "w") as f:
        json.dump(data, f, indent=1)


def build_all():
    reset()
    textures.generate()
    atl = {k: geo.Atlas(k) for k in ("interior", "exterior", "doors", "props")}
    mi, me, ms = geo.Mesh(atl["interior"], 1), geo.Mesh(atl["exterior"], 2), geo.Mesh(atl["exterior"], 3)
    c = arch.Ctx(mi, me)
    arch.build(c)
    garden.build(c)
    garden.sky(ms)

    doors = []
    slot = {}
    for i, d in enumerate(c.doors):
        x, y, z = d["pos"]
        mat = T(x, y, z, d["yaw"])
        if d["kind"] == "shoji":
            it = D.shoji(atl["doors"], d["name"], mat, d["width"], 1000 + i)
        else:
            it = D.fusuma(atl["doors"], d["name"], mat, d["width"], 1000 + i, d["slot"])
        it.door = d
        doors.append(it)
    props = make_props(atl["props"])

    colls = {k: collection(k) for k in ("static", "doors", "props")}
    # atlases must be packed (all charts known) before meshes are emitted
    for it in doors + props:
        it.mesh()
    for a in atl.values():
        a.pack()

    zones = [(mi, "static_interior", "interior"), (me, "static_exterior", "exterior"), (ms, "sky", "exterior")]
    for mesh, name, lm in zones:
        ob = mesh.to_object(name, collection=colls["static"])
        ob["lightmap"] = "lightmap_%s.png" % lm
    info = {"doors": [], "props": []}
    for key, items in (("doors", doors), ("props", props)):
        for it in items:
            ob, pieces = it.build(colls[key])
            for o in [ob] + pieces:
                o["lightmap"] = "lightmap_%s.png" % key
            e = {"name": it.name, "type": it.kind, "node": it.name, "position": gl(it.matrix.translation),
                 "yaw_deg": round(math.degrees(it.matrix.to_euler().z), 3),
                 "rotation_quat_xyzw": quat(math.degrees(it.matrix.to_euler().z)),
                 "size": [round(it.size[0], 3), round(it.size[1], 3), round(it.size[2], 3)],
                 "fracture_nodes": [p.name for p in pieces], "lightmap": "lightmap_%s.png" % key}
            if key == "doors":
                e["initially_slid_open"] = it.door["open"]
                e["collision"] = {"center": gl(it.matrix.translation + Vector((0, 0, D.DH / 2))),
                                  "half_extents": [round(it.size[0] / 2, 4), D.DH / 2, round(it.size[2] / 2, 4)],
                                  "yaw_deg": e["yaw_deg"]}
            else:
                sx, sy, sz = it.size
                e["collision"] = {"center": gl(it.matrix.translation + Vector((0, 0, sy / 2))),
                                  "half_extents": [round(sx / 2, 4), round(sy / 2, 4), round(sz / 2, 4)], "yaw_deg": e["yaw_deg"]}
                e["blocks_movement"] = sy > 0.3 and it.kind != "bottle" and it.name not in ("vase_shelf",)
            info[key].append(e)

    info["collision"] = [{"name": n, "center": gl(cn), "half_extents": [round(h[0], 4), round(h[2], 4), round(h[1], 4)],
                          "yaw_deg": round(yaw, 3)} for n, cn, h, yaw in c.cols]
    info["lights"] = []
    for l in LIGHTS:
        e = {"name": l["name"], "type": l["type"], "casts_shadow": l["shadow"], "color_linear": list(l["color"])}
        if l["type"] == "point":
            wsr = l["watts"] / (4 * math.pi)
            e.update(position=gl(l["pos"]), power_w=l["watts"], intensity_w_per_sr=round(wsr, 3),
                     intensity_candela=round(wsr * 683, 1), source_radius_m=l["source_radius"], range_m=l["range"])
            if l["prop"]:
                e["attached_prop"] = l["prop"]
        else:
            d = Vector(l["direction"]).normalized()
            e.update(direction=gl(d), irradiance_w_per_m2=l["irradiance"], illuminance_lux=round(l["irradiance"] * 683, 1),
                     source_angle_deg=l["source_angle_deg"])
        info["lights"].append(e)
    export(colls["static"], os.path.join(c_.OUT, "house_static.glb"))
    export(colls["doors"], os.path.join(c_.OUT, "doors.glb"))
    export(colls["props"], os.path.join(c_.OUT, "props.glb"))
    write_json(info)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(c_.WORK, "house.blend"), compress=False)
    fills = {k: [(ch.rect, ch.fill) for ch in a.charts if ch.fill is not None and ch.rect] for k, a in atl.items()}
    json.dump({"info": info, "fills": fills, "density": {k: a.density for k, a in atl.items()}},
              open(os.path.join(c_.WORK, "build_info.json"), "w"))
    for name, col in colls.items():
        tris = sum(len(o.data.polygons) for o in col.objects if "__frac_" not in o.name)
        frac = sum(len(o.data.polygons) for o in col.objects if "__frac_" in o.name)
        print("TRIS", name, tris, "fracture", frac, "objects", len(col.objects))
    print("doors", len(doors), "props", len(props), "materials", len(bpy.data.materials))


if __name__ == "__main__":
    build_all()
