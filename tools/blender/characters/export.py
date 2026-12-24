"""Export the GLBs and characters.json."""
import json, math, os, sys
import bpy
from mathutils import Vector, Matrix
import numpy as np
import mesh, anim, clips, weapon, preview, skin, validate
from skeleton import *


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def gltf(path, anims=False):
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=False, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_tangents=True, export_skins=True,
        export_influence_nb=4, export_all_influences=False, export_def_bones=False,
        export_animations=anims, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_frame_range=False, export_optimize_animation_size=False, export_anim_single_armature=True,
        export_reset_pose_bones=True, export_rest_position_armature=True, export_image_format='AUTO',
        export_materials='EXPORT')
    print('exported', path, os.path.getsize(path))


def character_stage(out, tex, kind):
    clear()
    arm, ob, tris = mesh.build_character(kind, tex)
    print(kind, 'triangles', sum(tris.values()))
    gltf(os.path.join(out, kind + '.glb'))


def weapon_stage(out, tex):
    for name in ('katana', 'scabbard'):
        clear()
        ob, tris = weapon.build(name, tex)
        print(name, 'triangles', tris)
        gltf(os.path.join(out, name + '.glb'))


def solve_clip(clip):
    infos, frames = [], []
    for c in clip.channels():
        info = {}
        frames.append(anim.solve(c, info))
        infos.append(info)
    vel = Vector((0, 0, 0))
    if 'ground_speed' in clip.meta:
        d = clip.meta['direction']
        vel = Vector((-d[0], -d[1], 0)) * clip.meta['ground_speed']
    anim.secondary(frames, clip.loop, vel)
    return frames, infos


C = Matrix.Rotation(-math.pi / 2, 4, 'X')      # Blender armature space -> glTF


def joint_worlds(sk):
    """glTF joint matrices of a solved frame (matches what the exporter writes)."""
    out = {}
    for n in ORDER:
        rest = anim.REST_Q[n].to_matrix().to_4x4()
        rest.translation = HEAD[n]
        pose = (sk.D[n] @ anim.REST_Q[n]).to_matrix().to_4x4()
        pose.translation = sk.P[n]
        out[n] = np.array(C @ pose)
    return out


def floor_lift(frames, skins):
    """Raise whole frames where the skinned body (either character) would sink below the floor."""
    need = []
    for sk in frames:
        w = joint_worlds(sk)
        short = 0.0
        for s in skins:
            y = s.eval(w)[:, 1]
            short = max(short, -y[s.core].min() - 0.004, -y[~s.core].min() - 0.018)
        need.append(short if short > 0.003 else 0.0)
    n = len(need)
    wide = [max(need[max(0, i - 2):i + 3]) for i in range(n)]
    smooth_ = [max(need[i], sum(wide[max(0, i - 2):i + 3]) / len(wide[max(0, i - 2):i + 3])) for i in range(n)]
    for sk, z in zip(frames, smooth_):
        if z > 0:
            for name in sk.P:
                if name != 'root':
                    sk.P[name] = sk.P[name] + Vector((0, 0, z))


def capsules(arm):
    """Body hit volumes as capsules in bone-local (glTF joint) space."""
    spec = [('head', (0, -0.005, 1.60), (0, 0.0, 1.66), 0.098), ('neck', (0, 0.01, 1.47), (0, 0.008, 1.54), 0.060),
            ('chest', (0, 0.012, 1.22), (0, 0.012, 1.38), 0.165), ('spine', (0, 0.01, 1.08), (0, 0.01, 1.20), 0.140),
            ('hips', (-0.05, 0.008, 0.96), (0.05, 0.008, 0.96), 0.140)]
    for n in ('l', 'r'):
        for bone, child, r in (('upperarm_', 'forearm_', 0.062), ('forearm_', 'hand_', 0.048), ('thigh_', 'shin_', 0.098), ('shin_', 'foot_', 0.072)):
            spec.append((bone + n, tuple(HEAD[bone + n]), tuple(HEAD[child + n]), r))
        spec.append(('hand_' + n, tuple(HEAD['hand_' + n]), tuple(TAIL['hand_' + n]), 0.045))
        spec.append(('foot_' + n, tuple(HEAD['foot_' + n]), tuple(HEAD['toe_' + n]), 0.055))
    out = []
    for bone, a, b, r in spec:
        m = arm.data.bones[bone].matrix_local.inverted()
        out.append(dict(bone=bone, a=[round(v, 4) for v in m @ Vector(a)], b=[round(v, 4) for v in m @ Vector(b)], radius=r))
    return out


def anim_stage(out):
    clear()
    bpy.context.scene.render.fps = anim.FPS
    arm = mesh.make_armature()
    anim.init_rest(arm)
    report = {}
    all_clips = clips.all_clips()
    meta = {}
    skins = [skin.Skin(validate.GLB(os.path.join(out, k + '.glb'))) for k in ('player', 'rival')]
    for clip in all_clips:
        frames, infos = solve_clip(clip)
        floor_lift(frames, skins)
        anim.write_action(arm, clip.name, frames)
        entry = dict(duration=round(clip.dur, 4), frames=clip.frames, loop=clip.loop, ground_speed=0.0,
                     hit_window=None, combo_window=None, cancel=None)
        for k, v in clip.meta.items():
            entry[k] = v
        if 'direction' in entry:
            entry['direction_gltf_xz'] = [-entry['direction'][0], entry['direction'][1]]
            del entry['direction']
        if 'move' in entry:
            d = entry['move']['direction']
            entry['move']['direction_gltf_xz'] = [-d[0], d[1]]
            del entry['move']['direction']
        meta[clip.name] = entry
        report[clip.name] = dict(
            reach_r=max(i['reach_r'] for i in infos), reach_l=max(i['reach_l'] for i in infos),
            wrist_r=max(i['wrist_r'] for i in infos), wrist_l=max(i['wrist_l'] for i in infos),
            blade=blade_clearance(frames, infos))
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    gltf(os.path.join(out, 'anims.glb'), True)
    doc = dict(
        units='metres', up='+Y', forward='+Z', fps=anim.FPS,
        files=dict(player='player.glb', rival='rival.glb', animations='anims.glb', katana='katana.glb', scabbard='scabbard.glb'),
        note='Clips live only in anims.glb; all three skinned files share node names and rest pose.',
        joints=len(ORDER),
        attachments=dict(
            drawn=dict(model='katana.glb', joint='hand_r_weapon', transform='identity'),
            sheathed=dict(model='katana.glb', joint='hip_scabbard', transform='identity'),
            scabbard=dict(model='scabbard.glb', joint='hip_scabbard', transform='identity'),
            left_hand=dict(joint='hand_l_weapon', transform='identity', note='frame of the left grip')),
        weapon_space=dict(
            origin='centre of the right-hand grip', blade_axis='+Y', edge_axis='+Z',
            blade_base=[0.0, weapon.BLADE_BASE, 0.0], blade_tip=[0.0, weapon.BLADE_TIP, -weapon.SORI],
            left_grip=[0.0, -weapon.LEFT_GRIP, 0.0]),
        root_motion='All clips are in place. Move the capsule in code with ground_speed (loops) or move{} (dodges).',
        capsules=capsules(arm),
        clips=meta)
    with open(os.path.join(out, 'characters.json'), 'w') as f:
        json.dump(doc, f, indent=1)
    print('CLIPREPORT')
    for k, v in report.items():
        print('  %-14s reach %.3f %.3f wrist %3.0f %3.0f blade_clear %.3f %s@%d' % (
            k, v['reach_r'], v['reach_l'], v['wrist_r'], v['wrist_l'], v['blade'][0], v['blade'][1], v['blade'][2]))


def seg_dist(p1, q1, p2, q2):
    from mathutils.geometry import intersect_line_line
    best = 1e9
    for i in range(17):
        p = p1.lerp(q1, i / 16)
        d = q2 - p2
        t = max(0.0, min(1.0, (p - p2).dot(d) / max(d.length_squared, 1e-9)))
        best = min(best, (p - (p2 + d * t)).length)
    return best


def blade_clearance(frames, infos):
    """Smallest (distance - radius) between the blade and the wielder's own head, torso and legs."""
    body = [('head', 'head', 0.10), ('chest', 'neck', 0.13), ('hips', 'chest', 0.12),
            ('thigh_l', 'shin_l', 0.07), ('thigh_r', 'shin_r', 0.07), ('shin_l', 'foot_l', 0.05), ('shin_r', 'foot_r', 0.05)]
    worst = (9.0, '-', 0)
    for i, (sk, info) in enumerate(zip(frames, infos)):
        G, a, e = info['sword']
        for na, nb, r in body:
            p2 = sk.P[na]
            q2 = sk.P[nb] if na != 'head' else sk.P['head'] + sk.D['head'] @ Vector((0, 0, 0.13))
            d = seg_dist(G + a * weapon.BLADE_BASE, G + a * weapon.BLADE_TIP, p2, q2) - r
            if d < worst[0]:
                worst = (d, na, i)
    return worst


def run(out, prev, args):
    tex = os.path.join(prev, 'textures')
    everything = 'all' in args
    for kind in ('player', 'rival'):
        if everything or kind in args or 'models' in args:
            character_stage(out, tex, kind)
    if everything or 'weapons' in args or 'models' in args:
        weapon_stage(out, tex)
    if everything or 'anims' in args:
        anim_stage(out)
    if everything or 'validate' in args:
        import validate
        validate.run(out, prev)
    if everything or 'preview' in args:
        import sheets
        sheets.run(out, prev, [a for a in args if a.startswith('clip=')])


