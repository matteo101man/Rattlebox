"""Re-import the exported files and render them the way the game would:
real-time direct light (no bounces) + albedo * baked lightmap."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import common as C
from lights import LIGHTS
from bake import gpu, add_lights, shadowless


def bl(p):
    """glTF -> Blender."""
    return Vector((p[0], -p[2], p[1]))


def setup_materials():
    cache, images = {}, {}
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        lmname = o.get("lightmap")
        if not lmname:
            continue
        if lmname not in images:
            images[lmname] = bpy.data.images.load(os.path.join(C.OUT, lmname))
            images[lmname].colorspace_settings.name = "Non-Color"
        for slot in o.material_slots:
            src = slot.material
            base = src.name.split(".")[0]
            key = (src.name, lmname)
            if key not in cache:
                m = src.copy()
                cache[key] = m
                nt = m.node_tree
                new = nt.nodes.new
                L = nt.links.new
                b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
                out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
                lp = new("ShaderNodeLightPath")
                if b.inputs["Emission Color"].links:
                    mul = new("ShaderNodeMath"); mul.operation = "MULTIPLY"
                    mul.inputs[0].default_value = b.inputs["Emission Strength"].default_value
                    L(lp.outputs["Is Camera Ray"], mul.inputs[1])
                    L(mul.outputs[0], b.inputs["Emission Strength"])
                else:
                    uv = new("ShaderNodeUVMap"); uv.uv_map = o.data.uv_layers[1].name
                    t = new("ShaderNodeTexImage"); t.image = images[lmname]; t.extension = "EXTEND"
                    L(uv.outputs[0], t.inputs["Vector"])
                    g = new("ShaderNodeGamma"); g.inputs["Gamma"].default_value = C.LM_GAMMA
                    L(t.outputs["Color"], g.inputs["Color"])
                    mul = new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"
                    L(g.outputs[0], mul.inputs[0])
                    if b.inputs["Base Color"].links:
                        L(b.inputs["Base Color"].links[0].from_socket, mul.inputs[1])
                    sc = new("ShaderNodeVectorMath"); sc.operation = "SCALE"
                    L(mul.outputs[0], sc.inputs[0])
                    k = new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[0].default_value = C.LM_RANGE
                    L(lp.outputs["Is Camera Ray"], k.inputs[1])
                    L(k.outputs[0], sc.inputs["Scale"])
                    em = new("ShaderNodeEmission")
                    L(sc.outputs[0], em.inputs["Color"])
                    add = new("ShaderNodeAddShader")
                    cur = out.inputs["Surface"].links[0].from_socket
                    L(cur, add.inputs[0]); L(em.outputs[0], add.inputs[1])
                    L(add.outputs[0], out.inputs["Surface"])
                    if base == "shoji_paper":
                        # thin translucent paper: transmits light from the far side
                        tr = new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (0.35, 0.3, 0.2, 1)
                        add2 = new("ShaderNodeAddShader")
                        L(add.outputs[0], add2.inputs[0]); L(tr.outputs[0], add2.inputs[1])
                        L(add2.outputs[0], out.inputs["Surface"])
                if base == "lamp_paper":
                    shadowless(m)
                m.cycles.emission_sampling = "NONE"
            slot.material = cache[key]


def fighter(pos, yaw, col):
    """Grey-box stand-in, preview only (never exported)."""
    m = bpy.data.materials.new("dummy"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = 0.8
    parts = [((0, 0.11, 0.45), 0.085, 0.9), ((0, -0.11, 0.45), 0.085, 0.9), ((0, 0, 1.18), 0.2, 0.62), ((0, 0.25, 1.15), 0.06, 0.6), ((0, -0.25, 1.15), 0.06, 0.6)]
    root = bpy.data.objects.new("fighter", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = pos; root.rotation_euler.z = yaw
    obs = []
    for p, r, h in parts:
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=r, depth=h, location=p)
        obs.append(bpy.context.object)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(0, 0, 1.66)); obs.append(bpy.context.object)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.4, -0.25, 1.1)); s = bpy.context.object; s.scale = (0.9, 0.02, 0.03); s.rotation_euler.y = -0.5; obs.append(s)
    for o in obs:
        o.parent = root
        o.data.materials.append(m)


# name: (camera, target, horizontal fov) in Blender coordinates
VIEWS = {
    "01_third_person_hall": ((-6.1, -2.4, 2.05), (0.5, 0.6, 1.05), 75),
    "02_third_person_north": ((0.6, -4.5, 2.1), (-0.2, 1.0, 1.15), 78),
    "03_eye_tokonoma": ((1.2, 1.2, 1.6), (3.9, 5.5, 1.15), 70),
    "04_eye_south_garden": ((-1.4, 1.6, 1.6), (0.8, -6.0, 1.05), 78),
    "05_eye_west": ((0.5, -1.0, 1.6), (-7.0, 0.6, 1.35), 80),
    "06_engawa": ((-6.4, -5.9, 1.6), (4.0, -6.9, 0.9), 75),
    "07_garden": ((2.0, -11.0, 1.7), (10.5, -7.0, 0.7), 75),
    "08_garden_back_at_house": ((6.2, -11.4, 2.3), (2.0, -3.0, 1.5), 80),
    "09_study": ((-7.45, 0.5, 1.7), (-10.6, 3.6, 0.8), 85),
    "10_armory": ((-7.5, -0.5, 1.7), (-10.5, -3.6, 0.9), 85),
    "11_tearoom": ((-0.9, 5.4, 1.75), (-4.8, 7.9, 0.7), 85),
    "12_east": ((-2.2, -2.6, 1.7), (7.0, 1.6, 1.3), 78),
    "13_high_corner": ((6.5, -4.5, 3.0), (-2.0, 1.5, 0.6), 85),
}


def run(views=None, res=(1280, 720), samples=64, broken=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in ("house_static.glb", "doors.glb", "props.glb"):
        bpy.ops.import_scene.gltf(filepath=os.path.join(C.OUT, f))
    scene = bpy.context.scene
    gpu(scene)
    for o in bpy.data.objects:
        if "__frac_" in o.name:
            o.hide_render = True
        if o.name == "sky" or o.name.startswith("andon_"):
            o.visible_shadow = False
    if broken:
        # show a few broken items with their pieces scattered
        import random
        rng = random.Random(3)
        for name in ("door_s1_1", "door_n1_1", "screen_e", "table_ne", "vase_toko", "andon_1"):
            bpy.data.objects[name].hide_render = True
            for o in bpy.data.objects:
                if o.name.startswith(name + "__frac_"):
                    o.hide_render = False
                    centre = bpy.data.objects[name].location
                    d = o.location - centre
                    o.location = o.location + Vector((d.x * 0.35 + rng.uniform(-.1, .1), d.y * 0.35 + rng.uniform(-.1, .1), d.z * 0.12))
                    o.rotation_mode = "XYZ"
                    o.rotation_euler.x += rng.uniform(-0.25, 0.25); o.rotation_euler.y += rng.uniform(-0.25, 0.25)
    setup_materials()
    add_lights(scene)
    w = bpy.data.worlds.new("black"); scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    info = json.load(open(os.path.join(C.OUT, "house.json")))
    for sp, col in ((info["spawns"]["player"], (0.02, 0.05, 0.2, 1)), (info["spawns"]["enemy"], (0.25, 0.02, 0.02, 1))):
        fighter(bl(sp["position"]), math.radians(sp["yaw_deg"]), col)
    c = scene.cycles
    c.samples = samples
    c.max_bounces = 0
    c.diffuse_bounces = 0
    c.glossy_bounces = 0
    c.transmission_bounces = 0
    c.transparent_max_bounces = 12
    c.use_denoising = True
    c.denoiser = "OPTIX"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = res
    cam = bpy.data.cameras.new("cam")
    cam.clip_start = 0.05
    co = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(co)
    scene.camera = co
    for name, (p, t, fov) in VIEWS.items():
        if views and not any(name.startswith(v) for v in views):
            continue
        co.location = p
        co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(fov)
        scene.render.filepath = os.path.join(C.PREVIEW, ("broken_" if broken else "") + name + ".png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    run([v for v in a if v != "broken"], broken="broken" in a)
