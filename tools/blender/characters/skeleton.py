"""The one shared skeleton (identical rest joints for both characters)."""
import math
from mathutils import Vector, Matrix
from common import V

JOINTS = []   # (name, parent, head, tail)
J = {}


def add(name, parent, head, tail=None):
    head = V(head)
    tail = V(tail) if tail is not None else head + V((0, 0, 0.05))
    JOINTS.append((name, parent, head, tail))
    J[name] = (parent, head, tail)


ARM_ANGLE = math.radians(36)
L_UPPER, L_FORE = 0.285, 0.255
L_THIGH_Z, L_KNEE_Z, L_ANKLE_Z = 0.905, 0.495, 0.085


def arm_dir(s):
    return V((s * math.sin(ARM_ANGLE), 0, -math.cos(ARM_ANGLE)))


def hand_frame(s):
    """Rest hand frame: f wrist->knuckles, a grip axis (thumb side), p palm normal. s=+1 left, -1 right."""
    f = arm_dir(s)
    a = V((0, -1, 0))
    p = f.cross(a) if s > 0 else a.cross(f)
    return f, a, p.normalized()


def shoulder_pos(s):
    return V((s * 0.175, 0.012, 1.415))


def wrist_pos(s):
    return shoulder_pos(s) + arm_dir(s) * (L_UPPER + L_FORE)


FINGER_OFF = {'index': 0.0265, 'middle': 0.0085, 'ring': -0.0095, 'pinky': -0.027}
FINGER_LEN = {'index': 0.070, 'middle': 0.078, 'ring': 0.072, 'pinky': 0.058}
KNUCKLE = 0.092


FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
SEG = (0.45, 0.31, 0.24)


def finger_points(s, name):
    """Four points: knuckle, two joints, tip (rest pose, slightly curled toward the palm)."""
    f, a, p = hand_frame(s)
    w = wrist_pos(s)
    if name == 'thumb':
        base = w + f * 0.024 + a * 0.024 + p * 0.004
        dirs = [(f * 0.55 + a * 0.72 + p * 0.40), (f * 0.78 + a * 0.45 + p * 0.40), (f * 0.90 + a * 0.22 + p * 0.36)]
        lens = [0.036, 0.029, 0.024]
    else:
        base = w + f * (KNUCKLE - (0.006 if name == 'pinky' else 0)) + a * FINGER_OFF[name]
        ln = FINGER_LEN[name]
        lens = [ln * k for k in SEG]
        dirs = [f * math.cos(c) + p * math.sin(c) for c in (0.08, 0.20, 0.34)]
    pts = [base]
    for d, ln in zip(dirs, lens):
        pts.append(pts[-1] + d.normalized() * ln)
    return pts


# weapon space placement when sheathed (Blender): grip origin and blade direction, edge up
SAYA_POS = V((0.135, -0.150, 1.035))
SAYA_DIR = V((0.20, 0.90, -0.38)).normalized()
_e = V((0, 0, 1)) - SAYA_DIR * SAYA_DIR.z
SAYA_EDGE = _e.normalized()

add('root', None, (0, 0, 0), (0, 0, 0.1))
add('hips', 'root', (0, 0.008, 0.945), (0, 0.008, 1.06))
add('spine', 'hips', (0, 0.012, 1.06), (0, 0.012, 1.20))
add('chest', 'spine', (0, 0.012, 1.20), (0, 0.008, 1.45))
add('neck', 'chest', (0, 0.008, 1.455), (0, 0.006, 1.545))
add('head', 'neck', (0, 0.006, 1.545), (0, 0.006, 1.72))
for s, n in ((1, 'l'), (-1, 'r')):
    sh = shoulder_pos(s)
    d = arm_dir(s)
    el = sh + d * L_UPPER
    wr = wrist_pos(s)
    f, a, p = hand_frame(s)
    add('shoulder_' + n, 'chest', (s * 0.035, 0.012, 1.41), sh)
    add('upperarm_' + n, 'shoulder_' + n, sh, el)
    add('forearm_' + n, 'upperarm_' + n, el, wr)
    add('forearm_twist_' + n, 'forearm_' + n, el + d * (L_FORE * 0.55), wr)
    add('hand_' + n, 'forearm_' + n, wr, wr + f * KNUCKLE)
    for fname in FINGERS:
        pts = finger_points(s, fname)
        prev = 'hand_' + n
        for k in range(3):
            add('%s%d_%s' % (fname, k + 1, n), prev, pts[k], pts[k + 1])
            prev = '%s%d_%s' % (fname, k + 1, n)
    add('sleeve_a_' + n, 'upperarm_' + n, sh + d * 0.16, sh + d * 0.16 + V((0, 0, -0.17)))
    add('sleeve_b_' + n, 'forearm_' + n, el + d * 0.08, el + d * 0.08 + V((0, 0, -0.19)))
    x = s * 0.095
    add('thigh_' + n, 'hips', (x, 0.004, L_THIGH_Z), (x, -0.004, L_KNEE_Z))
    add('shin_' + n, 'thigh_' + n, (x, -0.004, L_KNEE_Z), (x, 0.012, L_ANKLE_Z))
    add('foot_' + n, 'shin_' + n, (x, 0.012, L_ANKLE_Z), (x, -0.095, 0.030))
    add('toe_' + n, 'foot_' + n, (x, -0.095, 0.030), (x, -0.155, 0.028))
    add('hakama_f_' + n, 'shin_' + n, (s * 0.105, -0.085, 0.47), (s * 0.115, -0.11, 0.17))
    add('hakama_b_' + n, 'shin_' + n, (s * 0.105, 0.085, 0.47), (s * 0.115, 0.12, 0.17))
    add('hakama_s_' + n, 'thigh_' + n, (s * 0.19, 0.0, 0.68), (s * 0.215, 0.0, 0.38))
add('hair1', 'head', (0, 0.088, 1.705), (0, 0.140, 1.640))
add('hair2', 'hair1', (0, 0.140, 1.640), (0, 0.152, 1.530))
add('hair3', 'hair2', (0, 0.152, 1.530), (0, 0.150, 1.420))
for s, n in ((1, 'l'), (-1, 'r')):
    add('lock1_' + n, 'head', (s * 0.082, -0.022, 1.665), (s * 0.090, -0.028, 1.590))
    add('lock2_' + n, 'lock1_' + n, (s * 0.090, -0.028, 1.590), (s * 0.080, -0.030, 1.510))
add('obi_1', 'hips', (0.055, -0.125, 1.015), (0.072, -0.150, 0.920))
add('obi_2', 'obi_1', (0.072, -0.150, 0.920), (0.082, -0.160, 0.820))
add('hip_scabbard', 'hips', SAYA_POS, SAYA_POS + SAYA_DIR * 0.1)


def grip_frame(s):
    """Armature-space point the hilt axis passes through at rest, plus (axis, edge)."""
    f, a, p = hand_frame(s)
    return wrist_pos(s) + f * 0.076 + p * 0.031, a, f


for s, n in ((-1, 'r'), (1, 'l')):
    g, a, f = grip_frame(s)
    add('hand_%s_weapon' % n, 'hand_' + n, g, g + a * 0.1)

# bones whose local frame matters for attachments: (bone Y, bone Z)
ROLL = {'hip_scabbard': SAYA_EDGE}
for s, n in ((-1, 'r'), (1, 'l')):
    ROLL['hand_%s_weapon' % n] = grip_frame(s)[2]

PARENT = {n: p for n, p, h, t in JOINTS}
HEAD = {n: h for n, p, h, t in JOINTS}
TAIL = {n: t for n, p, h, t in JOINTS}
ORDER = [n for n, p, h, t in JOINTS]
assert len(ORDER) <= 128, len(ORDER)
