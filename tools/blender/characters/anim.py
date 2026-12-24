"""Pose solver (two-bone IK, grip, secondary motion) and keyframe writer.

Authoring space is (r, f, u) = (character right, forward, up) in metres, angles in degrees:
yaw + turns left, pitch + bends forward / toe down, roll + leans left."""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion
from common import V, rfu, clamp, lerp, smooth
from skeleton import *
from weapon import LEFT_GRIP

FPS = 30
DOWN = V((0, 0, -1))
REACH = (L_UPPER + L_FORE) * 0.975
GRIP_F, GRIP_P = 0.076, 0.031
REST_Q = {}


def basis(a, b):
    """Orthonormal frame with first column a and second as close to b as possible."""
    x = V(a).normalized()
    y = V(b) - x * V(b).dot(x)
    if y.length < 1e-6:
        y = x.orthogonal()
    y.normalize()
    return Matrix((x, y, x.cross(y))).transposed()


def delta(a0, b0, a1, b1):
    return (basis(a1, b1) @ basis(a0, b0).transposed()).to_quaternion()


def rot(yaw, pitch, roll):
    return (Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(pitch))
            @ Quaternion((0, 1, 0), math.radians(roll)))


def A(v):
    """authoring triple -> Blender vector."""
    return rfu(v[0], v[1], v[2])


def two_bone(root, target, l1, l2, pole):
    d = target - root
    dist = clamp(d.length, abs(l1 - l2) + 0.02, (l1 + l2) * 0.999)
    u = d.normalized()
    cosa = clamp((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1, 1)
    p = pole - u * pole.dot(u)
    if p.length < 1e-5:
        p = u.orthogonal()
    p.normalize()
    mid = root + u * (l1 * cosa) + p * (l1 * math.sqrt(1 - cosa * cosa))
    return mid, root + u * dist, p


class Skel:
    """World pose: D[bone] = world rotation from rest, P[bone] = head position."""

    def __init__(self):
        self.D, self.P = {}, {}
        self.D['root'], self.P['root'] = Quaternion(), V((0, 0, 0))

    def place(self, name, q, pos=None):
        par = PARENT[name]
        if pos is None:
            pos = self.P[par] + self.D[par] @ (HEAD[name] - HEAD[par])
        self.D[name], self.P[name] = q, pos

    def follow(self, name, extra=None):
        q = self.D[PARENT[name]]
        self.place(name, q @ extra if extra else q)


def saya_frame(sk):
    n = 'hip_scabbard'
    return sk.P[n], sk.D[n] @ SAYA_DIR, sk.D[n] @ SAYA_EDGE


def _raise(d, z):
    """Unit vector with the same heading as d and vertical component z."""
    z = clamp(z, -0.99, 0.99)
    h = V((d.x, d.y, 0))
    h = h.normalized() if h.length > 1e-5 else V((0, 1, 0))
    return h * math.sqrt(1 - z * z) + V((0, 0, z))


def solve(c, info=None):
    """c: channel dict -> Skel."""
    sk = Skel()
    hq = rot(*c['hip_r'])
    hpos = HEAD['hips'] + A(c['hip_p'])

    # ---- feet targets first so the pelvis can be lowered to keep them reachable
    feet = {}
    for s, n in ((1, 'l'), (-1, 'r')):
        r, f, lift, yaw, pitch = c['f' + n]
        fq = rot(yaw, pitch, 0)
        flat = rot(yaw, 0, 0)
        ankle0 = A((r, f, 0)) + V((0, 0, L_ANKLE_Z))
        ball = V((0, -0.105, -L_ANKLE_Z))
        heel = V((0, 0.060, -L_ANKLE_Z))
        piv = ball if pitch >= 0 else heel
        planted = 1 - smooth(0.0, 0.12, lift)
        ankle = ankle0 + (flat @ piv - fq @ piv) * planted + V((0, 0, lift))
        # no part of the sole may go under the floor (the toe stays flatter than the foot near it)
        ball_rest = V((0, -0.090, -L_ANKLE_Z))
        tipv = V((0, -0.077, 0.0))
        toe_q = flat if (pitch > 0 and lift < 0.03) else fq
        for _ in range(2):
            if (ankle + fq @ ball_rest + toe_q @ tipv).z < -0.002:
                toe_q = toe_q.slerp(flat, 0.7)
        low = min((ankle + fq @ V((0, 0.062, -L_ANKLE_Z))).z, (ankle + fq @ ball_rest).z, (ankle + fq @ ball_rest + toe_q @ tipv).z)
        if low < 0:
            ankle = ankle - V((0, 0, low))
        feet[n] = (ankle, fq, flat, toe_q, lift)
    l1 = (HEAD['shin_l'] - HEAD['thigh_l']).length
    l2 = (HEAD['foot_l'] - HEAD['shin_l']).length
    for _ in range(3):
        for n in ('l', 'r'):
            hipj = hpos + hq @ (HEAD['thigh_' + n] - HEAD['hips'])
            d = feet[n][0] - hipj
            maxl = (l1 + l2) * 0.995
            horiz = math.hypot(d.x, d.y)
            if d.length > maxl and horiz < maxl:
                need = math.sqrt(maxl * maxl - horiz * horiz)
                if -d.z > need:
                    hpos.z -= (-d.z - need)
    sk.place('hips', hq, hpos)
    cq = rot(*c['chest_r'])
    sk.place('spine', hq.slerp(cq, 0.5))
    sk.place('chest', cq)
    headq = rot(*c['head_r'])
    sk.place('neck', cq.slerp(headq, 0.45))
    sk.place('head', headq)

    # ---- legs
    for s, n in ((1, 'l'), (-1, 'r')):
        ankle, fq, flat, toe_q, lift = feet[n]
        root = sk.P['hips'] + hq @ (HEAD['thigh_' + n] - HEAD['hips'])
        pole = A(c['kn_' + n]) + (flat @ V((s * 0.12, 0, 0)))
        pole = flat @ pole if abs(c['kn_' + n][2]) < 0.5 else pole
        knee, ank, bend = two_bone(root, ankle, l1, l2, pole)
        for bone, a, b, parent_pos in (('thigh_' + n, root, knee, None), ('shin_' + n, knee, ank, None)):
            rest_d = TAIL[bone] - HEAD[bone]
            q = delta(rest_d, V((0, -1, 0)), b - a, bend)
            sk.place(bone, q, a)
        sk.place('foot_' + n, fq, ank)
        sk.place('toe_' + n, toe_q)

    # ---- scabbard
    sab_q = hq @ rot(*c['sab_r'])
    sab_p = sk.P['hips'] + hq @ (SAYA_POS - HEAD['hips'] + A(c['sab_p']))
    aim = clamp(c['sab_w'][0])
    if aim > 0:      # lying down: settle the scabbard along a world direction
        cur = sab_q @ SAYA_DIR
        sab_q = Quaternion().slerp(cur.rotation_difference(A(c['sab_d']).normalized()), aim) @ sab_q
    # never let the scabbard cross the floor: lift its mouth, then tilt it up about the mouth
    sab_p.z = max(sab_p.z, 0.05)
    cur = sab_q @ SAYA_DIR
    need = (0.035 - sab_p.z) / 0.80
    if cur.z < need:
        sab_q = cur.rotation_difference(_raise(cur, need)) @ sab_q
    sk.place('hip_scabbard', sab_q, sab_p)

    # ---- sword frame
    sp, sd_, se = saya_frame(sk)
    G = A(c['sw_p'])
    a = A(c['sw_d']).normalized()
    e = A(c['sw_e']).normalized()
    w = clamp(c['in_saya'][0])
    if w > 0:
        slide = c['slide'][0]
        G = G.lerp(sp - sd_ * slide, w)
        a = a.lerp(sd_, w).normalized()
        e = e.lerp(se, w)
    # the drawn sword stays above the floor too (grip, tip and pommel)
    if w < 0.5:
        G.z = max(G.z, 0.060)
        lo, hi = (0.022 - G.z) / 0.765, (G.z - 0.022) / 0.23
        if not lo <= a.z <= hi:
            a = _raise(a, clamp(a.z, lo, hi))
    e = (e - a * e.dot(a))
    e = e.normalized() if e.length > 1e-5 else a.orthogonal().normalized()

    # ---- shoulders
    for s, n in ((1, 'l'), (-1, 'r')):
        cq_inv = sk.D['chest'].inverted()
        shoulder = sk.P['chest'] + sk.D['chest'] @ (HEAD['upperarm_' + n] - HEAD['chest'])
        wsword = G - a * (LEFT_GRIP if s > 0 else 0)
        whand = wsword.lerp(A(c[n + 'h_p']), 1 - clamp(c[n + '_w'][0]))
        local = cq_inv @ (whand - shoulder)
        up = clamp((local.z + 0.25) / 0.55)
        fw = clamp(-local.y / 0.55)
        across = clamp(-s * local.x / 0.4)
        lift = Quaternion((0, 1, 0), -s * math.radians(20) * up)
        prot = Quaternion((0, 0, 1), -s * math.radians(16) * max(fw * 0.6, across))
        sk.place('shoulder_' + n, sk.D['chest'] @ lift @ prot)

    # ---- hand targets (grip on sword, grip on scabbard, or free)
    def grip_target(s, centre, axis, edge, elbow, bias, roll_side):
        fore = (centre - elbow).normalized()
        f = fore - axis * fore.dot(axis)
        f = (f.normalized() if f.length > 1e-4 else axis.orthogonal()) + edge * bias
        f = (f - axis * f.dot(axis)).normalized()
        pn = axis.cross(f) if s < 0 else f.cross(axis)
        return centre - f * GRIP_F - pn * GRIP_P, f

    def free_target(s, n):
        fdir = A(c[n + 'h_f']).normalized()
        pn = A(c[n + 'h_n'])
        pn = (pn - fdir * pn.dot(fdir)).normalized()
        axis = pn.cross(fdir) if s < 0 else fdir.cross(pn)
        target = A(c[n + 'h_p'])
        target.z = max(target.z, 0.060)
        return target, fdir, axis

    hands = {}
    shift = V((0, 0, 0))
    for attempt in range(6):
        worst, push = 0.0, V((0, 0, 0))
        for s, n in ((-1, 'r'), (1, 'l')):
            shoulder = sk.P['shoulder_' + n] + sk.D['shoulder_' + n] @ (HEAD['upperarm_' + n] - HEAD['shoulder_' + n])
            pole = A(c['el_' + n])
            pole = sk.D['chest'] @ pole
            sw_w = clamp(c[n + '_w'][0])
            sa_w = clamp(c['lsaya'][0]) if s > 0 else 0.0
            fwrist, ffdir, faxis = free_target(s, n)
            centre_sw = G + shift - a * (LEFT_GRIP if s > 0 else 0)
            centre_sa = sp + sd_ * 0.105
            elbow = shoulder + pole.normalized() * 0.2
            for it in range(5):
                wr, fd, ax = fwrist, ffdir, faxis
                if sa_w > 0:
                    w2, f2 = grip_target(s, centre_sa, sd_, se, elbow, -0.35, s)
                    wr, fd, ax = wr.lerp(w2, sa_w), fd.slerp(f2, sa_w), ax.slerp(sd_, sa_w)
                if sw_w > 0:
                    w2, f2 = grip_target(s, centre_sw, a, e, elbow, 0.55, s)
                    wr, fd, ax = wr.lerp(w2, sw_w), fd.slerp(f2, sw_w), ax.slerp(a, sw_w)
                elbow, wact, bend = two_bone(shoulder, wr, L_UPPER, L_FORE, pole)
            hands[n] = (shoulder, elbow, wact, bend, fd, ax, sw_w, wr)
            over = (wr - shoulder).length - REACH
            if over > 0 and sw_w > 0.5 and w < 0.5:
                push += (shoulder - wr).normalized() * over
                worst = max(worst, over)
        if worst < 0.001:
            break
        shift += push

    G = G + shift
    for s, n in ((-1, 'r'), (1, 'l')):
        shoulder, elbow, wrist, bend, fdir, axis, sw_w, wanted = hands[n]
        rd = arm_dir(s)
        back = V((0, 1, 0))
        qu = delta(rd, back, elbow - shoulder, bend)
        qf = delta(rd, back, wrist - elbow, bend)
        sk.place('upperarm_' + n, qu, shoulder)
        sk.place('forearm_' + n, qf, elbow)
        f0, a0, p0 = hand_frame(s)
        fdir = fdir.normalized()
        axis = (axis - fdir * axis.dot(fdir)).normalized()
        qh = delta(f0, a0, fdir, axis)
        # twist: share the pronation between the forearm and the wrist
        ax = (wrist - elbow).normalized()
        v0 = qf @ a0
        v1 = qh @ a0
        v0 = (v0 - ax * v0.dot(ax)).normalized()
        v1 = (v1 - ax * v1.dot(ax)).normalized()
        ang = math.atan2(v0.cross(v1).dot(ax), v0.dot(v1))
        sk.place('forearm_twist_' + n, Quaternion(ax, ang * 0.65) @ qf)
        sk.place('hand_' + n, qh, wrist)
        g = clamp(c['grip_' + n][0])
        curl_axis = f0.cross(p0).normalized()
        for name in FINGERS:
            total = 0.0
            for k in range(3):
                bone = '%s%d_%s' % (name, k + 1, n)
                if name == 'thumb':
                    ang_k = lerp((0.02, 0.05, 0.05)[k], (0.50, 0.55, 0.55)[k], g)
                    d0 = (TAIL['thumb1_' + n] - HEAD['thumb1_' + n]).normalized()
                    ax_k = d0.cross((p0 + f0 * 0.45 - a0 * 0.75).normalized()).normalized()
                else:
                    extra = {'index': -0.06, 'middle': 0.0, 'ring': 0.04, 'pinky': 0.10}[name]
                    ang_k = lerp((0.10, 0.18, 0.10)[k] + extra * 0.6, (1.12, 1.12, 0.80)[k] + extra * 0.3, g)
                    ax_k = curl_axis
                total += ang_k
                sk.place(bone, qh @ Quaternion(ax_k, total if name != 'thumb' else total))
        if info is not None:
            info['reach_' + n] = (wanted - wrist).length
            info['wrist_' + n] = math.degrees(fdir.angle((wrist - elbow).normalized()))

    # ---- weapon bones: the exact sword frame on the right hand
    gf = grip_frame(-1)
    sk.place('hand_r_weapon', delta(gf[1], gf[2], a, e), G)
    sk.follow('hand_l_weapon')
    if info is not None:
        info['sword'] = (G, a, e)
    return sk


# --------------------------------------------------------------------------- secondary motion
CHAINS = [  # bone, gravity, stiffness, damping, max angle
    ('hair1', 0.10, 0.20, 0.72, 35), ('hair2', 0.35, 0.14, 0.78, 55), ('hair3', 0.55, 0.10, 0.82, 65),
    ('lock1_l', 0.60, 0.16, 0.74, 50), ('lock2_l', 0.75, 0.12, 0.78, 60), ('lock1_r', 0.60, 0.16, 0.74, 50), ('lock2_r', 0.75, 0.12, 0.78, 60),
    ('obi_1', 0.55, 0.12, 0.78, 55), ('obi_2', 0.75, 0.10, 0.80, 70),
    ('sleeve_a_l', 0.78, 0.13, 0.76, 115), ('sleeve_b_l', 0.80, 0.11, 0.78, 125),
    ('sleeve_a_r', 0.78, 0.13, 0.76, 115), ('sleeve_b_r', 0.80, 0.11, 0.78, 125),
    ('hakama_f_l', 0.30, 0.16, 0.74, 28), ('hakama_b_l', 0.35, 0.14, 0.76, 34), ('hakama_s_l', 0.40, 0.16, 0.74, 25),
    ('hakama_f_r', 0.30, 0.16, 0.74, 28), ('hakama_b_r', 0.35, 0.14, 0.76, 34), ('hakama_s_r', 0.40, 0.16, 0.74, 25)]


def secondary(frames, loop, velocity):
    """Damped pendulums on top of the solved frames. velocity = character ground velocity (m/s, Blender)."""
    n = len(frames)
    seq = []
    if loop:
        cyc = n - 1
        seq = [i % cyc for i in range(cyc * 5)]
    else:
        seq = [0] * 40 + list(range(n))
    SUB = 2
    for bone, grav, stiff, damp, maxang in CHAINS:
        par = PARENT[bone]
        u = (TAIL[bone] - HEAD[bone]).normalized()
        L = (TAIL[bone] - HEAD[bone]).length
        x = None
        vel = V((0, 0, 0))
        out = [None] * n
        for k, i in enumerate(seq):
            sk = frames[i]
            dp = sk.D[par]
            head = sk.P[par] + dp @ (HEAD[bone] - HEAD[par])
            desired = dp @ u
            goal = desired.lerp(DOWN, grav) - velocity * 0.07 * (0.4 + grav)
            goal = goal.normalized() if goal.length > 1e-5 else DOWN
            if x is None:
                x = head + goal * L
            for _ in range(SUB):
                vel = vel * damp ** (1 / SUB) + (head + goal * L - x) * stiff
                x = x + vel / SUB
                d = (x - head).normalized()
                ang = d.angle(goal) if d.length > 0 else 0
                lim = math.radians(maxang)
                if ang > lim:
                    d = goal.slerp(d, lim / ang)
                if bone.startswith('hair') and bone != 'hair1':
                    fwd = sk.D['chest'] @ V((0, -1, 0))
                    over = d.dot(fwd) - 0.02
                    if over > 0:
                        d = (d - fwd * over).normalized()
                if bone.startswith('sleeve'):
                    # keep the hanging cloth out of the torso
                    side = 1 if bone.endswith('l') else -1
                    inward = sk.D['chest'] @ V((-side, 0, 0))
                    tip = head + d * L
                    local = sk.D['chest'].inverted() @ (tip - sk.P['chest'])
                    if local.x * side < 0.19 and -0.3 < local.z < 0.3 and abs(local.y) < 0.14:
                        d = (d - inward * 0.5).normalized()
                floor = 0.10 if bone.startswith('hakama') else (0.07 if bone.startswith('sleeve') else 0.04)
                if head.z + d.z * L < floor:
                    d = _raise(d, (floor - head.z) / L)
                x = head + d * L
            q = (dp @ u).rotation_difference((x - head).normalized()) @ dp
            out[i] = (q, head)
        for i in range(n):
            j = i % (n - 1) if loop else i
            frames[i].D[bone], frames[i].P[bone] = out[j]


# --------------------------------------------------------------------------- writing actions
def local_pose(sk, bone):
    """(location, quaternion) of the pose channel."""
    rq = REST_Q[bone]
    par = PARENT[bone]
    if par is None:
        return V((0, 0, 0)), Quaternion()
    dpi = sk.D[par].inverted()
    q = rq.inverted() @ dpi @ sk.D[bone] @ rq
    expected = sk.P[par] + sk.D[par] @ (HEAD[bone] - HEAD[par])
    loc = rq.inverted() @ (dpi @ (sk.P[bone] - expected))
    return loc, q


TRANSLATED = {'hips', 'hip_scabbard', 'hand_r_weapon'}


def write_action(arm, name, frames):
    act = bpy.data.actions.new(name)
    slot = act.slots.new(id_type='OBJECT', name='Armature')
    strip = act.layers.new('L').strips.new(type='KEYFRAME')
    bag = strip.channelbag(slot, ensure=True)
    n = len(frames)
    for bone in ORDER:
        locs, quats = [], []
        prev = None
        for sk in frames:
            loc, q = local_pose(sk, bone)
            q.normalize()
            if prev is not None and q.dot(prev) < 0:
                q.negate()
            prev = q
            locs.append(loc)
            quats.append(q)
        chans = [('rotation_quaternion', 4, quats)]
        if bone in TRANSLATED:
            chans.append(('location', 3, locs))
        for prop, dim, data in chans:
            for k in range(dim):
                fc = bag.fcurves.new('pose.bones["%s"].%s' % (bone, prop), index=k)
                fc.keyframe_points.add(n)
                co = []
                for i, v in enumerate(data):
                    co += [float(i), v[k]]
                fc.keyframe_points.foreach_set('co', co)
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
                fc.update()
    ad = arm.animation_data or arm.animation_data_create()
    track = ad.nla_tracks.new()
    track.name = name
    s = track.strips.new(name, 0, act)
    s.action_slot = slot
    track.mute = True
    return act


def init_rest(arm):
    for b in arm.data.bones:
        REST_Q[b.name] = b.matrix_local.to_quaternion()
