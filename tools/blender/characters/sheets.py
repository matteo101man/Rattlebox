"""Contact sheets rendered from the exported GLBs (end-to-end check of the deliverables)."""
import json, math, os
import bpy
from mathutils import Matrix, Vector, Quaternion
import preview

B2W = Matrix.Rotation(-math.pi / 2, 4, 'X')   # joint frame -> weapon-model placement


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


class Actor:
    def __init__(self, out, kind):
        objs = load(os.path.join(out, kind + '.glb'))
        self.arm = next(o for o in objs if o.type == 'ARMATURE')
        self.katana = load(os.path.join(out, 'katana.glb'))[0]
        self.saya = load(os.path.join(out, 'scabbard.glb'))[0]
        for pb in self.arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        self.meta = None

    def pose(self, action, frame, meta):
        ad = self.arm.animation_data or self.arm.animation_data_create()
        ad.action = action
        ad.action_slot = action.slots[0]
        bpy.context.scene.frame_set(int(frame))
        bpy.context.view_layer.update()
        # frame_set is scene-wide: freeze this actor's pose so posing the other one cannot move it
        held = [(p, p.location.copy(), p.rotation_quaternion.copy()) for p in self.arm.pose.bones]
        ad.action = None
        for p, loc, rot in held:
            p.location, p.rotation_quaternion = loc, rot
        bpy.context.view_layer.update()
        t = frame / 30
        drawn = True
        ev = meta.get('events', {})
        if action.name.startswith('idle_sheathed'):
            drawn = False
        if 'weapon_to_hand' in ev:
            drawn = t >= ev['weapon_to_hand']
        if 'weapon_to_hip' in ev:
            drawn = t < ev['weapon_to_hip']
        mw = self.arm.matrix_world
        pb = self.arm.pose.bones
        self.saya.matrix_world = mw @ pb['hip_scabbard'].matrix @ B2W
        self.katana.matrix_world = mw @ pb['hand_r_weapon' if drawn else 'hip_scabbard'].matrix @ B2W


def actions(out):
    before = set(bpy.data.actions)
    objs = load(os.path.join(out, 'anims.glb'))
    acts = {a.name.split('.')[0].replace('_Armature', ''): a for a in bpy.data.actions if a not in before}
    for o in objs:
        bpy.data.objects.remove(o)
    return acts


def run(out, prev, filt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    meta = json.load(open(os.path.join(out, 'characters.json')))['clips']
    player = Actor(out, 'player')
    acts = actions(out)
    want = [f.split('=')[1] for f in filt] or None
    preview.setup(res=(330, 420), samples=12)
    sheets = []
    for name, m in meta.items():
        if want and name not in want:
            continue
        a = acts[name]
        n = m['frames']
        count = 8
        cells = []
        rows = []
        for view, az in (('quarter', 40), ('side', 90)):
            cells = []
            for k in range(count):
                if m['loop']:
                    f = round(k * n / count)
                else:
                    f = round(k * n / (count - 1))
                    hw = m.get('hit_window')
                    if hw:     # make sure the contact frames are visible
                        keys = [0, n * 0.12, (hw[0] - 0.08) * 30, hw[0] * 30, (hw[0] + hw[1]) * 15, hw[1] * 30, (hw[1] * 30 + n) / 2, n]
                        f = round(keys[k])
                player.pose(a, f, m)
                wide = name.startswith('death')
                preview.camera((0, 0.0, 0.55 if wide else 0.92), az, 8, 6.0, ortho=3.3 if wide else 2.35)
                cells.append(preview.label(preview.shot(os.path.join(prev, 'textures')), '%s %d' % (name, f), s=2))
            rows.append(preview.grid(cells, count))
        import numpy as np
        preview.save(np.concatenate([rows[0], np.full((4, rows[0].shape[1], 3), 0.0, np.float32), rows[1]]), os.path.join(prev, 'clip_%s.png' % name))
    if want:
        return
    fight(out, prev, meta, player, acts)


def fight(out, prev, meta, player, acts):
    rival = Actor(out, 'rival')
    pairs = [('slash_1', 11, 'guard_hit', 2, 1.45), ('slash_2', 10, 'hit_front', 3, 1.35), ('slash_3', 12, 'stagger', 6, 1.30),
             ('parried', 6, 'parry', 6, 1.40), ('thrust', 11, 'dodge_r', 7, 1.45), ('guard_loop', 0, 'heavy_slash', 17, 1.45),
             ('victory', 60, 'death_front', 60, 1.5), ('idle_sheathed', 0, 'idle_ready', 0, 2.2)]
    cells = []
    preview.setup(res=(640, 420), samples=16)
    for an, af, bn, bf, gap in pairs:
        player.arm.location = (0, gap / 2, 0)
        rival.arm.location = (0, -gap / 2, 0)
        rival.arm.rotation_mode = 'XYZ'
        rival.arm.rotation_euler = (0, 0, 0)
        player.arm.rotation_mode = 'XYZ'
        player.arm.rotation_euler = (0, 0, 0)
        # characters face -Y; turn the rival around so they face each other
        player.arm.location = (0, gap / 2, 0)
        rival.arm.rotation_euler = (0, 0, math.pi)
        rival.arm.location = (0, -gap / 2, 0)
        rival.pose(acts[bn], bf, meta[bn])
        player.pose(acts[an], af, meta[an])
        bpy.context.view_layer.update()
        rm = rival.arm.matrix_world
        preview.camera((0, 0, 0.9), 78, 8, 6.0, ortho=3.7)
        cells.append(preview.label(preview.shot(os.path.join(prev, 'textures')), '%s vs %s' % (an, bn)))
    preview.save(preview.grid(cells, 2), os.path.join(prev, 'fight.png'))
