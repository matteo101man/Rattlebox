"""Bake indirect + sky light (Cycles, GPU) into the second UV set and write lightmap PNGs.
Direct light of the lamps and the moon is NOT included: the game draws it in real time."""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
import common as C
from lights import LIGHTS, SKY_AMBIENT


def gpu(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    names = []
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
        if d.use:
            names.append(d.name)
    assert names, "no OptiX GPU"
    scene.cycles.device = "GPU"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = C.THREADS
    print("GPU:", names)


def add_lights(scene):
    obs = []
    for l in LIGHTS:
        if l["type"] == "point":
            d = bpy.data.lights.new(l["name"], "POINT")
            d.energy = l["watts"]
            d.shadow_soft_size = l["source_radius"]
            d.use_shadow = l["shadow"]
        else:
            d = bpy.data.lights.new(l["name"], "SUN")
            d.energy = l["irradiance"]
            d.angle = math.radians(l["source_angle_deg"])
        d.color = l["color"]
        o = bpy.data.objects.new(l["name"], d)
        if l["type"] == "point":
            o.location = l["pos"]
        else:
            o.rotation_euler = Vector(l["direction"]).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)
        obs.append(o)
    return obs


def shadowless(mat):
    """Let light out of lamp paper / glass (the engine does not shadow with it)."""
    nt = mat.node_tree
    out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(src, mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])


def joined(objs, name):
    """Temporary single mesh (keeps both UV sets) so one bake covers many objects."""
    bpy.ops.object.select_all(action="DESELECT")
    dup = []
    for o in objs:
        d = o.copy()
        d.data = o.data.copy()
        bpy.context.scene.collection.objects.link(d)
        d.select_set(True)
        dup.append(d)
    bpy.context.view_layer.objects.active = dup[0]
    bpy.ops.object.join()
    dup[0].name = name
    return dup[0]


def bake_pass(obj, img, direct, indirect, samples):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    for m in obj.data.materials:
        nt = m.node_tree
        n = nt.nodes.get("BAKE")
        if not n:
            n = nt.nodes.new("ShaderNodeTexImage")
            n.name = "BAKE"
        n.image = img
        nt.nodes.active = n
    obj.data.uv_layers.active = obj.data.uv_layers["UVLight"]
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    flt = set()
    if direct:
        flt.add("DIRECT")
    if indirect:
        flt.add("INDIRECT")
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=flt, margin=4, margin_type="EXTEND", use_clear=True, uv_layer="UVLight")
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)[..., :3].copy()


def denoise(arr, name):
    h, w, _ = arr.shape
    src = bpy.data.images.new("dn_in", w, h, float_buffer=True, alpha=True)
    src.colorspace_settings.name = "Non-Color"
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = arr
    src.pixels.foreach_set(a.ravel())
    sc = bpy.data.scenes.new("comp")
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    i = nt.nodes.new("CompositorNodeImage"); i.image = src
    d = nt.nodes.new("CompositorNodeDenoise"); d.use_hdr = True; d.prefilter = "NONE"
    o = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(i.outputs["Image"], d.inputs["Image"])
    nt.links.new(d.outputs["Image"], o.inputs["Image"])
    path = os.path.join(C.WORK, name + ".exr")
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_depth = "32"
    r.threads_mode = "FIXED"; r.threads = C.THREADS
    r.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    res = bpy.data.images.load(path)
    res.colorspace_settings.name = "Non-Color"
    b = np.empty(w * h * 4, np.float32)
    res.pixels.foreach_get(b)
    bpy.data.images.remove(res)
    bpy.data.images.remove(src)
    bpy.data.scenes.remove(sc)
    return np.maximum(b.reshape(h, w, 4)[..., :3], 0)


def run(samples=1024):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(C.WORK, "house.blend"))
    binfo = json.load(open(os.path.join(C.WORK, "build_info.json")))
    scene = bpy.context.scene
    gpu(scene)
    lamps = add_lights(scene)
    world = bpy.data.worlds.new("dusk")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*SKY_AMBIENT, 1)
    bg.inputs["Strength"].default_value = 1.0
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 5

    for m in bpy.data.materials:
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Strength"].default_value = 0.0
        b.inputs["Alpha"].default_value = 1.0
        b.inputs["Metallic"].default_value = 0.0
        for link in list(b.inputs["Metallic"].links):
            m.node_tree.links.remove(link)
        if m.name in ("lamp_paper",):
            shadowless(m)

    cols = bpy.data.collections
    static = {o.name: o for o in cols["static"].objects}
    static["sky"].hide_render = True
    intact = {k: [o for o in cols[k].objects if "__frac_" not in o.name] for k in ("doors", "props")}
    for k in ("doors", "props"):
        for o in cols[k].objects:
            if "__frac_" in o.name:
                o.hide_render = True
    stats = {}
    for name in ("interior", "exterior", "doors", "props"):
        t0 = time.time()
        for o in intact["doors"]:
            o.hide_render = name != "doors"
        for o in intact["props"]:
            o.hide_render = False
        if name in ("doors", "props"):
            target = joined(intact[name], "bake_" + name)
            for o in intact[name]:
                o.hide_render = True
            target.hide_render = False
        else:
            target = static["static_" + name]
        img = bpy.data.images.new("lm_" + name, 2048, 2048, float_buffer=True, alpha=True)
        img.colorspace_settings.name = "Non-Color"
        # pass 1: bounce light from lamps, moon and sky
        for l in lamps:
            l.hide_render = False
        total = bake_pass(target, img, False, True, samples)
        # pass 2: direct light of the sky dome only
        for l in lamps:
            l.hide_render = True
        total += bake_pass(target, img, True, False, max(256, samples // 2))
        total = denoise(total, "lm_" + name)
        for rect, fill in binfo["fills"][name]:
            x, y, w, h, rot = rect
            total[max(y - 1, 0):y + h + 1, max(x - 1, 0):x + w + 1] = fill
        lit = total[total.sum(-1) > 1e-4]
        stats[name] = [float(np.percentile(lit.mean(-1), p)) for p in (10, 50, 90, 99.5)]
        enc = np.clip(total / C.LM_RANGE, 0, 1) ** (1 / C.LM_GAMMA)
        C.write_png(os.path.join(C.OUT, "lightmap_%s.png" % name), (enc[::-1] * 255 + 0.5).astype(np.uint8))
        if name in ("doors", "props"):
            bpy.data.objects.remove(target)
        print("baked %s in %.0fs, L percentiles 10/50/90/99.5 = %s" % (name, time.time() - t0, np.round(stats[name], 3)))


if __name__ == "__main__":
    run(int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 1024)
