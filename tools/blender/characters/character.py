"""Procedural geometry and skin weights for the two duelists."""
import math, random
from mathutils import Vector
from common import *
from skeleton import *

# --------------------------------------------------------------------------- specs
SPECS = {
    'player': dict(
        seed=3, bulk=1.00, skin=(0.80, 0.60, 0.47), hair=(0.035, 0.030, 0.038),
        kimono=(0.085, 0.175, 0.300), inner=(0.86, 0.83, 0.76), collar=(0.052, 0.085, 0.160),
        hakama=(0.150, 0.155, 0.170), sash=(0.70, 0.46, 0.12), accent=(0.72, 0.12, 0.09),
        leather=(0.22, 0.125, 0.070), wide_sleeve=True, tattsuke=False, kataginu=False,
        beard=False, old=False),
    'rival': dict(
        seed=11, bulk=1.11, skin=(0.63, 0.47, 0.36), hair=(0.52, 0.50, 0.48),
        kimono=(0.34, 0.055, 0.045), inner=(0.16, 0.14, 0.13), collar=(0.045, 0.040, 0.042),
        hakama=(0.105, 0.070, 0.060), sash=(0.11, 0.11, 0.12), accent=(0.40, 0.30, 0.15),
        leather=(0.075, 0.062, 0.058), wide_sleeve=False, tattsuke=True, kataginu=True,
        beard=True, old=True),
}


def W(**kw):
    return dict(kw)


def sd(s):
    return 'l' if s > 0 else 'r'


# --------------------------------------------------------------------------- torso
TORSO = [  # z, half width, half depth, centre y
    (0.950, .142, .108, .008), (1.040, .128, .096, .008), (1.140, .136, .102, .006),
    (1.260, .160, .119, .006), (1.350, .176, .116, .010), (1.420, .166, .096, .012),
    (1.460, .112, .070, .012), (1.484, .058, .052, .012), (1.498, .042, .040, .012)]


def torso_point(phi, z, off, bulk):
    rx, ry, cy = table(TORSO, z)
    rx, ry = rx * bulk, ry * (1 + (bulk - 1) * 1.2)
    sn, cs = math.sin(phi), math.cos(phi)
    ex = 0.82
    x = math.copysign(abs(sn) ** ex, sn) * (rx + off)
    y = cy - math.copysign(abs(cs) ** ex, cs) * (ry + off)
    return V((x, y, z))


def torso_w(p, *_):
    z, x = p.z, p.x
    if z < 1.06:
        w = mix_w(W(hips=1), W(spine=1), smooth(0.99, 1.10, z))
    elif z < 1.20:
        w = mix_w(mix_w(W(hips=1), W(spine=1), smooth(0.99, 1.10, z)), W(chest=1), smooth(1.12, 1.26, z))
    else:
        w = W(chest=1) if z > 1.26 else mix_w(W(spine=1), W(chest=1), smooth(1.12, 1.26, z))
    s = 1 if x > 0 else -1
    k = smooth(0.085, 0.175, abs(x)) * smooth(1.27, 1.38, z)
    if k > 0:
        w = mix_w(w, {'shoulder_' + sd(s): 0.65, 'upperarm_' + sd(s): 0.20, 'chest': 0.15}, k * 0.85)
    if z > 1.45:
        w = mix_w(w, W(neck=1), smooth(1.455, 1.50, z) * 0.4)
    return w


def torso_fold(phi, z):
    """Cloth creases: gathers above the sash, drag folds from the armpits."""
    a = math.sin(phi)
    gather = smooth(1.075, 1.12, z) * (1 - smooth(1.14, 1.27, z))
    d = 0.0040 * gather * math.sin(phi * 13 + 2.2 * math.sin(z * 23) + math.sin(phi * 3))
    drag = smooth(0.55, 0.95, abs(a)) * smooth(1.14, 1.22, z) * (1 - smooth(1.27, 1.33, z))
    d += 0.0032 * drag * math.sin((z - abs(a) * 0.10) * 150)
    blouse = 0.006 * math.exp(-((z - 1.11) / 0.022) ** 2)
    return d + blouse + 0.0009 * math.sin(phi * 7 + z * 60)


def torso(spec):
    b = spec['bulk']
    part = Part('torso', 1, 'kimono', 1.1)
    zs = [0.955 + 0.0125 * i for i in range(33)] + [1.366, 1.376, 1.386, 1.396, 1.406, 1.415, 1.424, 1.433, 1.442, 1.451, 1.459, 1.466, 1.473, 1.479, 1.485, 1.49, 1.497]
    zs = sorted(set(round(z, 4) for z in zs))
    n = 64
    rings = []
    for z in zs:
        rings.append([torso_point(2 * math.pi * j / n + math.pi, z, torso_fold(2 * math.pi * j / n + math.pi, z), b)
                      for j in range(n)])
    loft(part, rings, torso_w)
    return part


def ribbon(part, pts, width, thick, normal_fn, weight_fn, n=16):
    """Flat band following pts lying on a surface."""
    n = int(n * 2.4)
    path = resample(pts, n)
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        nr = normal_fn(p)
        s = t.cross(nr).normalized()
        w = width[i * len(width) // n] if isinstance(width, list) else width
        rings.append([p + s * w / 2, p + s * w / 4 + nr * thick, p - s * w / 4 + nr * thick,
                      p - s * w / 2, p - nr * 0.002])
    loft(part, rings, weight_fn)


def radial(p):
    return V((p.x * 0.6, p.y - 0.01, 0.01)).normalized()


def collars(spec):
    b = spec['bulk']
    parts = []
    for name, paint, off, wid, shift, order in (('collar_in', 'inner', 0.005, 0.030, 0.020, 0),
                                                ('collar', 'collar', 0.010, 0.044, 0.0, 1)):
        part = Part(name, 1, paint, 1.3)
        for s in (1, -1):
            lift = 0.004 if s > 0 else 0.0   # left panel lies over right
            keys = [(math.pi, 1.480), (s * 2.0, 1.478), (s * 1.15, 1.462), (s * 0.66, 1.415),
                    (s * 0.46, 1.34), (s * 0.27, 1.25), (s * 0.02, 1.17), (-s * 0.20, 1.10), (-s * 0.34, 1.055)]
            if s < 0:
                keys[0] = (-math.pi, 1.480)
            pts = []
            for phi, z in keys:
                zz = z - (shift * 0.9 if 1.07 < z < 1.47 else 0)
                ph = phi * (1 - shift * 9) if abs(phi) < 1.0 else phi
                pts.append(torso_point(ph, zz if order else z - shift * 0.4, off + lift, b))
            ribbon(part, pts, wid, 0.004, radial, torso_w, 22)
        parts.append(part)
    return parts


# --------------------------------------------------------------------------- arms
def arm_points(s):
    sh, d = shoulder_pos(s), arm_dir(s)
    return sh, d, sh + d * L_UPPER, wrist_pos(s)


def limb_frame(s):
    """(side, front) across the arm; side points outward/up, front forward."""
    d = arm_dir(s)
    front = V((0, -1, 0))
    out = V((s * math.cos(ARM_ANGLE), 0, math.sin(ARM_ANGLE)))
    return out, front


def arm_weight(s, t):
    """t = metres from shoulder along the arm."""
    n = sd(s)
    ua, fa, tw, hd = 'upperarm_' + n, 'forearm_' + n, 'forearm_twist_' + n, 'hand_' + n
    if t < 0.09:
        k = smooth(-0.04, 0.09, t)
        return {ua: 0.35 + 0.65 * k, 'shoulder_' + n: 0.35 * (1 - k), 'chest': 0.30 * (1 - k)}
    el = smooth(L_UPPER - 0.065, L_UPPER + 0.065, t)
    if el < 1:
        return {ua: 1 - el, fa: el}
    k = smooth(L_UPPER + 0.09, L_UPPER + 0.20, t)
    w = {fa: 1 - k, tw: k}
    h = smooth(L_UPPER + L_FORE - 0.035, L_UPPER + L_FORE + 0.012, t)
    return mix_w(w, {hd: 1}, h * 0.8)


def arm_ring(s, t, ry, rz, n=18, drop=0.0, fold=0.0, phase=0.0, crease=0.0):
    sh, d = shoulder_pos(s), arm_dir(s)
    out, front = limb_frame(s)
    c = sh + d * t
    ring = []
    down = V((0, 0, -1))
    dperp = (down - d * down.dot(d)).normalized()
    for j in range(n):
        a = 2 * math.pi * j / n
        k = 1 + fold * math.sin(a * 5 + phase) + crease * math.sin(t * 190 + 2.5 * math.sin(a * 2 + 1)) * (0.5 + 0.5 * math.sin(a * 3 + t * 20))
        p = c + front * (math.cos(a) * ry * k) + out * (math.sin(a) * rz * k)
        if drop > 0:
            below = max(0.0, (p - c).normalized().dot(dperp))
            p = p + V((0, 0, -1)) * drop * below ** 2.2
            p = c + V((p.x - c.x, (p.y - c.y) * (1 - 0.45 * below ** 3), p.z - c.z))
        ring.append(p)
    return ring


def sleeves(spec):
    b = spec['bulk']
    parts = []
    for s in (1, -1):
        n = sd(s)
        part = Part('sleeve_' + n, 1, 'sleeve', 0.95)
        if spec['wide_sleeve']:
            tbl = [(-0.020, .032, .030, 0), (0.0, .050, .046, 0), (0.05, .059, .058, 0.005), (0.11, .058, .060, 0.035),
                   (0.17, .056, .058, 0.085), (0.23, .058, .058, 0.135), (0.29, .062, .060, 0.175),
                   (0.34, .065, .062, 0.190), (0.385, .068, .064, 0.180), (0.40, .069, .065, 0.170)]
        else:
            tbl = [(-0.020, .034, .032, 0), (0.0, .052, .050, 0), (0.05, .061, .062, 0), (0.11, .056, .058, 0.005),
                   (0.17, .052, .052, 0.012), (0.23, .052, .052, 0.022), (0.27, .058, .058, 0.028),
                   (0.30, .062, .062, 0.022), (0.318, .050, .050, 0.004), (0.325, .044, .044, 0)]
        rows = []
        for i in range(34):
            t = lerp(tbl[0][0], tbl[-1][0], i / 33)
            rows.append(t)
        rings, info = [], []
        for t in rows:
            ry, rz, drop = table(tbl, t)
            rings.append(arm_ring(s, t, ry * b, rz * b, 36, drop, 0.065 * smooth(0.02, 0.2, t), t * 18,
                                  0.075 * math.exp(-((t - 0.27) / 0.08) ** 2) + 0.02 * smooth(0.02, 0.1, t)))
            info.append((t, drop))

        def wf(p, i, j, info=info, s=s, n=n):
            t, drop = info[i]
            w = arm_weight(s, t)
            sh, d = shoulder_pos(s), arm_dir(s)
            below = sh.z + d.z * t - p.z
            h = smooth(0.055, 0.19, below)
            if h > 0:
                k = smooth(0.22, 0.34, t)
                w = mix_w(w, {'sleeve_a_' + n: 1 - k, 'sleeve_b_' + n: k}, h * 0.9)
            return w
        loft(part, rings, wf)
        parts.append(part)

        # skin forearm
        arm = Part('forearm_' + n, 0, 'skin', 0.8)
        L = L_UPPER + L_FORE
        tbl = [(0.20, .036, .036), (0.29, .034, .033), (0.34, .040, .036), (0.40, .036, .032),
               (0.47, .028, .023), (0.515, .026, .019), (L + 0.012, .030, .018)]
        rings, ts = [], []
        for i in range(26):
            t = lerp(0.20, L + 0.012, i / 25)
            ry, rz = table(tbl, t)
            rings.append(arm_ring(s, t, ry * (0.5 + 0.5 * b), rz * (0.5 + 0.5 * b), 24))
            ts.append(t)
        loft(arm, rings, lambda p, i, j, ts=ts, s=s: arm_weight(s, ts[i]))
        parts.append(arm)
    return parts


# --------------------------------------------------------------------------- hands
def hands(spec):
    out = []
    k = 0.5 + 0.5 * spec['bulk']
    for s in (1, -1):
        n = sd(s)
        f, a, p = hand_frame(s)
        wr = wrist_pos(s)
        hand = 'hand_' + n
        part = Part('hand_' + n, 0, 'skin', 1.3)
        # palm: rounded-rectangle sections with knuckle ridge and thenar pad
        secs = [(-0.012, .026, .018, 0.000), (0.000, .029, .018, 0.001), (0.012, .033, .017, 0.002), (0.025, .037, .0165, 0.003),
                (0.040, .040, .016, 0.003), (0.055, .042, .015, 0.002), (0.070, .044, .0135, 0.001), (0.082, .0445, .0128, 0.000),
                (0.091, .043, .0118, -0.001), (0.098, .039, .0085, 0.000), (0.103, .033, .005, 0.000)]
        rings = []
        for t, hw, ht, off in secs:
            ring = []
            for j in range(28):
                an = 2 * math.pi * j / 28
                cs, sn = math.cos(an), math.sin(an)
                u = math.copysign(abs(cs) ** 0.7, cs) * hw * k - 0.001
                v = math.copysign(abs(sn) ** 0.7, sn) * ht * k + off
                thenar = 0.007 * math.exp(-((t - 0.030) / 0.022) ** 2 - ((u - 0.026) / 0.016) ** 2)
                heel = 0.003 * math.exp(-((t - 0.022) / 0.020) ** 2 - ((u + 0.026) / 0.014) ** 2)
                knuck = 0.0028 * math.exp(-((t - 0.090) / 0.008) ** 2) * max(0.0, math.cos((u + 0.0005) / 0.018 * 2 * math.pi))
                if sn > 0:
                    v += thenar + heel
                else:
                    v -= knuck
                ring.append(wr + f * t + a * u + p * v)
            rings.append(ring)
        loft(part, rings, lambda q, i, j: {hand: 0.6, 'forearm_twist_' + n: 0.4} if i < 2 else {hand: 1})

        for name in FINGERS:
            pts = finger_points(s, name)
            if name != 'thumb':
                pts = [q + a * (FINGER_OFF[name] * (k - 1)) for q in pts]
            bones = ['%s%d_%s' % (name, i + 1, n) for i in range(3)]
            rad = {'thumb': 0.0122, 'index': 0.0092, 'middle': 0.0094, 'ring': 0.0088, 'pinky': 0.0079}[name] * k
            d = [(pts[i + 1] - pts[i]).normalized() for i in range(3)]
            path = [pts[0] - d[0] * 0.014]
            rr, ws = [rad * 1.0], [{hand: 0.85, bones[0]: 0.15}]
            for i in range(3):
                a0, a1 = pts[i], pts[i + 1]
                b_prev = hand if i == 0 else bones[i - 1]
                taper = 1.0 - 0.09 * i
                for frac, rf, w in ((0.02, 1.13, {b_prev: 0.5, bones[i]: 0.5}), (0.22, 1.02, {b_prev: 0.12, bones[i]: 0.88}),
                                    (0.52, 0.94, {bones[i]: 1}), (0.82, 0.99, {bones[i]: 0.88, (bones[i + 1] if i < 2 else bones[i]): 0.12} if i < 2 else {bones[i]: 1})):
                    path.append(a0.lerp(a1, frac))
                    rr.append(rad * rf * taper)
                    ws.append(w)
            path += [pts[3] - d[2] * 0.004, pts[3] + d[2] * 0.0015]
            rr += [rad * 0.62, rad * 0.22]
            ws += [{bones[2]: 1}, {bones[2]: 1}]
            rings = tube_rings(path, rr, 12, hint=p, squash=0.90)
            loft(part, rings, lambda q, i, j: ws[i])
        out.append(part)
    return out


# --------------------------------------------------------------------------- waist, hakama, legs
def obi(spec):
    b = spec['bulk']
    part = Part('obi', 1, 'sash', 1.2)
    n = 72
    rings = []
    for z, off in ((0.985, .012), (0.99, .021), (1.015, .024), (1.04, .022), (1.065, .025), (1.085, .020), (1.092, .010)):
        rings.append([torso_point(2 * math.pi * j / n + math.pi, z, off, b) for j in range(n)])
    loft(part, rings, lambda p, i, j: {'hips': 0.6, 'spine': 0.4} if p.z > 1.04 else {'hips': 0.85, 'spine': 0.15})
    # knot and hanging tails
    hw = lambda p, *a: {'hips': 1}
    if spec['tattsuke']:
        base = torso_point(-0.6, 1.035, 0.03, b)
    else:
        base = torso_point(0.45, 1.035, 0.03, b)
    base = V((0.055, base.y if not spec['tattsuke'] else -0.135, 1.028))
    loft(part, tube_rings([base + V((-.035, .004, 0)), base + V((-.015, -.008, .002)), base + V((.015, -.008, -.002)),
                           base + V((.035, .004, 0))], [(.012, .012), (.024, .018), (.024, .018), (.012, .012)], 8, hint=UP), hw)
    for dx, ln in ((-0.012, 0.21), (0.016, 0.16)):
        pts = [base + V((dx, -.006, -.010)), base + V((dx * 1.8, -.026, -ln * 0.4)),
               base + V((dx * 2.6, -.036, -ln * 0.75)), base + V((dx * 3.0, -.040, -ln))]
        s = 1 if base.x > 0 else -1
        loft(part, tube_rings(pts, [(.014, .004), (.019, .004), (.022, .004), (.022, .003)], 8, hint=FWD),
             lambda p, i, j: {'hips': 1} if i < 1 else ({'hips': 0.3, 'obi_1': 0.7} if i < 2 else ({'obi_1': 0.4, 'obi_2': 0.6} if i < 3 else {'obi_2': 1})))
    return part


def hakama_legs(spec):
    b = spec['bulk']
    parts = []
    if spec['tattsuke']:
        tbl = [(0.405, .056, .061, .097), (0.425, .066, .072, .097),
               (0.47, .098, .105, .102), (0.55, .105, .112, .104), (0.68, .104, .116, .098),
               (0.80, .096, .120, .088), (0.90, .092, .122, .078), (0.98, .088, .116, .068), (1.035, .080, .100, .062)]
    else:
        tbl = [(0.090, .162, .176, .130), (0.20, .148, .164, .124), (0.36, .130, .150, .116), (0.50, .112, .137, .108),
               (0.68, .098, .126, .098), (0.80, .093, .126, .088), (0.90, .091, .124, .078), (0.98, .088, .116, .068),
               (1.035, .080, .100, .062)]
    z0 = tbl[0][0]
    zs = [z0, z0 + 0.012]
    for z in [0.17, 0.23, 0.30, 0.37, 0.43, 0.45, 0.47, 0.51, 0.56, 0.63, 0.70, 0.76, 0.81, 0.85, 0.89, 0.935, 0.98, 1.035]:
        if z > zs[-1] + 0.01:
            zs.append(z)
    n = 52
    zs = sorted(zs + [(u + v) / 2 for u, v in zip(zs, zs[1:]) if v - u > 0.022])
    for s in (1, -1):
        nm = sd(s)
        part = Part('hakama_' + nm, 1, 'hakama', 0.85)
        rings, angs = [], []
        for z in zs:
            rx, ry, cx = table(tbl, z)
            rx, ry = rx * b, ry * b
            amp = 0.15 * smooth(1.0, 0.50, z) + 0.025
            if spec['tattsuke']:
                amp = 0.07 * smooth(0.40, 0.55, z) * smooth(1.02, 0.8, z) + 0.015
            ring = []
            for j in range(n):
                a = 2 * math.pi * j / n      # 0 = front, pi/2 = outer side
                pleat = math.cos(a * 7)
                pleat = math.copysign(abs(pleat) ** 0.55, pleat)
                crease = math.sin(z * 120 + 3 * math.sin(a * 2 + s) + a) * (0.035 * math.exp(-((z - 0.50) / 0.09) ** 2) + 0.018 * math.exp(-((z - 0.84) / 0.07) ** 2))
                if spec['tattsuke']:
                    crease += 0.04 * math.sin(a * 11 + z * 60) * math.exp(-((z - 0.46) / 0.035) ** 2)
                k = 1 + amp * pleat + crease + 0.012 * math.sin(a * 3 + z * 17 * s)
                ex = lerp(1.0, 0.55, smooth(0.82, 0.96, z))      # boxier at the waist so nothing shows through
                sn, cs = math.sin(a), math.cos(a)
                x = s * (cx + math.copysign(abs(sn) ** ex, sn) * rx * k)
                y = 0.008 - math.copysign(abs(cs) ** ex, cs) * ry * k
                if z > 0.83:
                    limit = 0.003 - 0.0 * s
                    x = s * max(s * x, limit - 0.009)
                else:
                    x = s * max(s * x, -0.006 * smooth(0.6, 0.83, z) - 0.02 * smooth(0.5, 0.1, z))
                zz = z + (0.010 * pleat if z < z0 + 0.02 else 0)
                ring.append(V((x, y, zz)))
            rings.append(ring)

        def wf(p, i, j, s=s, nm=nm):
            z = zs[i]
            a = 2 * math.pi * j / n
            inner = clamp(1 - abs(p.x) / 0.07)
            th = smooth(1.00, 0.76, z)
            w = mix_w({'hips': 1}, {'thigh_' + nm: 1}, th * (1 - 0.55 * inner * smooth(0.7, 0.9, z)))
            kn = smooth(0.58, 0.42, z)
            if kn > 0:
                w = mix_w(w, {'shin_' + nm: 1}, kn)
            if not spec['tattsuke']:
                fl = smooth(0.62, 0.20, z) * 0.75
                cf, cb = max(0, math.cos(a)) ** 1.5, max(0, -math.cos(a)) ** 1.5
                cs = max(0, math.sin(a)) ** 2
                w = mix_w(w, {'hakama_f_' + nm: 1}, fl * cf)
                w = mix_w(w, {'hakama_b_' + nm: 1}, fl * cb)
                w = mix_w(w, {'hakama_s_' + nm: 1}, smooth(0.85, 0.45, z) * 0.45 * cs)
            return w
        loft(part, rings, wf)
        parts.append(part)
    return parts


def leg_weight(s, z):
    n = sd(s)
    if z > 0.40:
        return mix_w({'shin_' + n: 1}, {'thigh_' + n: 1}, smooth(0.44, 0.55, z))
    return mix_w({'foot_' + n: 1}, {'shin_' + n: 1}, smooth(0.075, 0.14, z))


def legs_feet(spec):
    parts = []
    b = 0.5 + 0.5 * spec['bulk']
    for s in (1, -1):
        n = sd(s)
        x = s * 0.095
        if spec['tattsuke']:
            part = Part('kyahan_' + n, 1, 'gaiter', 1.0)
            tbl = [(0.085, .040, .046), (0.14, .042, .047), (0.25, .052, .058), (0.33, .056, .064), (0.40, .050, .056), (0.45, .052, .054)]
            paint_skin = False
        else:
            part = Part('shinskin_' + n, 0, 'skin', 0.45)
            tbl = [(0.085, .034, .040), (0.14, .034, .040), (0.25, .046, .052), (0.33, .050, .058), (0.40, .044, .050), (0.55, .048, .050)]
        rings, zz = [], []
        for i in range(17):
            z = lerp(tbl[0][0], tbl[-1][0], i / 16)
            rx, ry = table(tbl, z)
            yc = 0.012 - (z - 0.085) / 0.41 * 0.016 + (0.010 * math.sin(clamp((z - 0.18) / 0.25) * math.pi))
            rings.append([V((x + math.sin(2 * math.pi * j / 20) * rx * b, yc - math.cos(2 * math.pi * j / 20) * ry * b, z)) for j in range(20)])
            zz.append(z)
        loft(part, rings, lambda p, i, j, s=s, zz=zz: leg_weight(s, zz[i]))
        parts.append(part)

        # foot in tabi
        foot = Part('foot_' + n, 1, 'tabi', 1.1)
        secs = [(0.062, .022, .050, .030), (0.048, .034, .072, .022), (0.012, .040, .100, .020), (-0.030, .042, .082, .018),
                (-0.070, .047, .058, .018), (-0.100, .050, .047, .018), (-0.130, .047, .041, .018),
                (-0.155, .036, .036, .019), (-0.168, .018, .030, .020)]
        rings = []
        for y, hw, top, bot in secs:
            cz, hz = (top + bot) / 2, (top - bot) / 2
            ring = []
            for j in range(22):
                a = 2 * math.pi * j / 22
                cs, sn = math.cos(a), math.sin(a)
                ring.append(V((x + math.copysign(abs(sn) ** 0.8, sn) * hw * b, y, cz + math.copysign(abs(cs) ** 0.7, cs) * hz)))
            rings.append(ring)

        def fw(p, *_a, n=n):
            if p.y < -0.085:
                return mix_w({'foot_' + n: 1}, {'toe_' + n: 1}, smooth(-0.085, -0.11, p.y))
            if p.z > 0.075:
                return {'foot_' + n: 0.6, 'shin_' + n: 0.4}
            return {'foot_' + n: 1}
        loft(foot, rings, fw)
        parts.append(foot)

        # straw sandal sole and thongs
        san = Part('sandal_' + n, 2, 'straw', 1.0)
        rings = []
        for y, hw in ((0.070, .014), (0.060, .034), (0.030, .046), (-0.040, .048), (-0.100, .056), (-0.140, .051), (-0.165, .034), (-0.174, .012)):
            rings.append([V((x + dx * hw * b, y, z)) for dx, z in
                          ((-1, .002), (-0.9, .019), (-0.4, .021), (0.4, .021), (0.9, .019), (1, .002), (0.4, -.0005), (-0.4, -.0005))])
        loft(san, rings, fw)
        for side in (1, -1):
            pts = [V((x + side * 0.046 * b, -0.040, 0.024)), V((x + side * 0.030 * b, -0.082, 0.060)), V((x + 0.0, -0.122, 0.050)), V((x - s * 0.004, -0.150, 0.030))]
            loft(san, tube_rings(resample(pts, 7), [0.0055] * 7, 6, hint=UP), fw)
        parts.append(san)
    return parts


# --------------------------------------------------------------------------- head
HEADTBL = [  # z, half width, front depth, back depth
    (1.500, .020, .058, -.008), (1.512, .036, .076, .006), (1.528, .052, .079, .024), (1.548, .061, .081, .052),
    (1.572, .069, .082, .076), (1.598, .074, .081, .090), (1.625, .077, .083, .096), (1.652, .078, .086, .097),
    (1.678, .074, .081, .092), (1.700, .063, .066, .079), (1.715, .046, .047, .058), (1.724, .026, .027, .034),
    (1.728, .004, .004, .006)]


def gauss(d, w):
    return math.exp(-(d / w) ** 2)


def face_disp(x, z):
    """Forward protrusion of the face surface."""
    ax = abs(x)
    d = 0.0
    nose = table([(1.556, 0), (1.566, .0), (1.573, .012), (1.580, .023), (1.588, .0205), (1.605, .0140), (1.620, .0095), (1.630, .004), (1.645, 0)], z)[0]
    wid = table([(1.56, .015), (1.578, .013), (1.60, .0078), (1.622, .0072), (1.645, .009)], z)[0]
    d += max(nose, 0) * math.exp(-(ax / wid) ** 2.6)
    d += 0.004 * gauss(ax - .012, .006) * gauss(z - 1.578, .006)            # nostril wings
    d -= 0.011 * gauss(ax - .031, .016) * gauss(z - 1.612, .0105)           # sockets
    d += 0.0080 * gauss(z - 1.632, .0070) * gauss(ax - .030, .028)          # brow ridge
    d += 0.0052 * gauss(ax - .052, .015) * gauss(z - 1.594, .012)           # cheekbone
    d -= 0.0048 * gauss(ax - .046, .016) * gauss(z - 1.562, .015)
    d += 0.0036 * gauss(x, .019) * gauss(z - 1.5520, .0042)                 # upper lip
    d += 0.0033 * gauss(x, .017) * gauss(z - 1.5390, .0044)                 # lower lip
    d -= 0.0046 * gauss(x, .024) * gauss(z - 1.5452, .0024)                 # mouth line
    d -= 0.0022 * gauss(x, .016) * gauss(z - 1.530, .004)
    d += 0.0045 * gauss(x, .020) * gauss(z - 1.515, .009)                   # chin
    lid = ((ax - .0305) / .0135) ** 2 + ((z - 1.6122) / .0062) ** 2
    d -= 0.0075 * (1 - smooth(0.55, 1.35, lid))                             # eye opening
    return d


def head_point(phi, z, off=0.0, face=True):
    w, f, bk = table(HEADTBL, z)
    sn, cs = math.sin(phi), math.cos(phi)
    x = math.copysign(abs(sn) ** 0.88, sn) * (w + off)
    depth = (f + off) if cs >= 0 else (bk + off)
    y = -math.copysign(abs(cs) ** (0.82 if cs > 0 else 0.95), cs) * depth
    if face and cs > 0.25:
        y -= face_disp(x, z) * smooth(0.25, 0.6, cs)
    return V((x, y + 0.002, z))


def head_w(p, *_a):
    if p.z < 1.535 and p.y > -0.035:
        return mix_w({'neck': 1}, {'head': 1}, smooth(1.50, 1.545, p.z))
    return {'head': 1}


def head(spec):
    parts = []
    part = Part('head', 0, 'face', 2.3)
    zs = [1.500, 1.506, 1.513, 1.519, 1.526, 1.531, 1.5355, 1.539, 1.5425, 1.5455, 1.549, 1.553, 1.557, 1.563, 1.569,
          1.575, 1.5805, 1.586, 1.592, 1.599, 1.605, 1.611, 1.617, 1.623, 1.629, 1.635, 1.643, 1.653, 1.666, 1.680,
          1.694, 1.706, 1.716, 1.723, 1.7275]
    zs = sorted(zs + [(u + v) / 2 for u, v in zip(zs, zs[1:]) if 1.50 < u < 1.645])
    n = 76
    rings = []
    for z in zs:
        ring = []
        for j in range(n):
            t = -math.pi + 2 * math.pi * j / n
            ring.append(head_point(t - 0.48 * math.sin(t), z))
        rings.append(ring)
    loft(part, rings, head_w)
    under = [[V((p.x, p.y, p.z)) for p in rings[0]]]
    under.append([V((p.x * 0.6, p.y * 0.45 + 0.006, 1.522)) for p in rings[0]])
    under.append([V((p.x * 0.08, p.y * 0.05 + 0.01, 1.540)) for p in rings[0]])
    loft(part, under, head_w, flip=None)
    parts.append(part)

    neck = Part('neck', 0, 'skin', 1.0)
    b = 0.3 + 0.7 * spec['bulk']
    rings = []
    zz = [1.435, 1.465, 1.49, 1.515, 1.545, 1.575]
    for z, r, cy in zip(zz, (.046, .044, .046, .046, .047, .048), (.012, .012, .012, .013, .018, .022)):
        rings.append([V((math.sin(2 * math.pi * j / 32) * r * b, cy - math.cos(2 * math.pi * j / 32) * r * b * 0.96, z)) for j in range(32)])
    nw = [{'chest': 1}, {'chest': 0.5, 'neck': 0.5}, {'neck': 1}, {'neck': 1}, {'neck': 0.4, 'head': 0.6}, {'head': 1}]
    loft(neck, rings, lambda p, i, j: nw[i])
    parts.append(neck)

    # eyes and lids
    eyes = Part('eyes', 0, 'eye', 2.4)
    lids = Part('lids', 0, 'lid', 1.8)
    R = 0.0112
    for s in (1, -1):
        c = V((s * 0.0305, -0.0550, 1.612))

        def sph(lat, lon, r):
            return c + V((math.sin(lon) * math.cos(lat) * r, -math.cos(lon) * math.cos(lat) * r, math.sin(lat) * r))
        rings = [[sph(lat, 2 * math.pi * j / 28 - math.pi, R) for j in range(28)]
                 for lat in [math.radians(a) for a in (-85, -68, -52, -38, -26, -16, -8, 0, 8, 16, 26, 38, 52, 68, 85)]]
        loft(eyes, rings, lambda *a: {'head': 1})
        # almond eye opening: lids as surfaces between an opening curve and a deeper rim
        for upper in (1, -1):
            rows = []
            for row in range(4):
                line = []
                for i in range(19):
                    q = i / 18 * 2 - 1
                    lon = q * math.radians(70)
                    open_lat = (23 if upper > 0 else -21) * (1 - q * q) + q * s * 3.0 + 1.0
                    far_lat = 55 if upper > 0 else -48
                    lat = math.radians(lerp(open_lat, far_lat, (0, 0.25, 0.6, 1.0)[row]))
                    rr = R + (0.0009, 0.0019, 0.0016, 0.0000)[row]
                    line.append(sph(lat, lon, rr))
                rows.append(line)
            loft(lids, rows, lambda *a: {'head': 1}, closed=False, flip=None)
    parts += [eyes, lids]

    ears = Part('ears', 0, 'skin', 1.3)
    for s in (1, -1):
        c = V((s * 0.0755, 0.014, 1.601))
        rings = []
        # (size, height off the skull): back face, helix rim, groove, antihelix ridge, bowl
        for sc, out in ((0.80, -0.006), (0.99, 0.002), (1.04, 0.0085), (0.97, 0.0115), (0.86, 0.0095), (0.76, 0.0045),
                        (0.64, 0.0075), (0.50, 0.0068), (0.36, 0.0022), (0.20, 0.0012), (0.04, 0.0010)):
            ring = []
            for j in range(28):
                a = 2 * math.pi * j / 28
                up, back = math.cos(a), math.sin(a)
                wide = 0.0155 * (1 - 0.34 * max(0.0, -up) ** 1.5)          # narrow lobe, round top
                y = back * wide * sc - (1 - sc) * 0.0030
                z = up * 0.0285 * sc - (1 - sc) * 0.004
                y += z * 0.22                                              # tilted back
                flare = out * (0.75 + 0.45 * max(-1.0, min(1.0, y / 0.0155)))
                if 0.3 < sc < 0.9 and back < -0.6:
                    flare += 0.004 * (-back - 0.6) * (1 - abs(up))          # tragus
                ring.append(c + V((s * flare, y, z)))
            rings.append(ring)
        loft(ears, rings, lambda *a: {'head': 1})
    parts.append(ears)
    return parts


# --------------------------------------------------------------------------- hair
def hair_w(p, *_a):
    if p.y > 0.085 and p.z < 1.70:
        if p.z > 1.60:
            return mix_w({'head': 1}, {'hair1': 1}, smooth(1.70, 1.63, p.z))
        if p.z > 1.47:
            return mix_w({'hair1': 1}, {'hair2': 1}, smooth(1.62, 1.52, p.z))
        return mix_w({'hair2': 1}, {'hair3': 1}, smooth(1.50, 1.40, p.z))
    return {'head': 1}


def hairline(phi, old):
    a = abs(phi)
    tbl = [(0, 1.674), (0.45, 1.677), (0.85, 1.664), (1.05, 1.628), (1.2, 1.610), (1.45, 1.640), (1.75, 1.634),
           (2.0, 1.575), (2.5, 1.550), (math.pi, 1.540)]
    z = table(tbl, a)[0]
    if old:
        z += 0.012 * gauss(a, 0.5)
    return z


def strand(part, pts, radii, n=10, seed=0, weight=hair_w, hint=FWD, rows=None):
    rows = rows or max(10, len(pts) * 3 + 2)
    n += 2
    wob = 0.16 if n > 6 else 0.0
    path = resample(pts, rows)
    rr = []
    for i in range(rows):
        x = i / (rows - 1) * (len(radii) - 1)
        k = min(int(x), len(radii) - 2)
        a, b = radii[k], radii[k + 1]
        a = a if isinstance(a, (tuple, list)) else (a, a)
        b = b if isinstance(b, (tuple, list)) else (b, b)
        rr.append((lerp(a[0], b[0], x - k), lerp(a[1], b[1], x - k)))
    rings = tube_rings(path, rr, n, hint=hint, mod=lambda i, a: 1 + wob * math.sin(a * 5 + seed + i * 0.35))
    loft(part, rings, weight)


def hair(spec):
    old = spec['old']
    rnd = random.Random(spec['seed'])
    cap = Part('haircap', 3, 'hair', 1.0)
    n = 64
    levels = 12
    rings = []
    for lv in range(levels):
        v = lv / (levels - 1)
        ring = []
        for j in range(n):
            phi = -math.pi + 2 * math.pi * j / n
            z0 = hairline(phi, old) + (rnd.uniform(-0.002, 0.002) if lv < 2 else 0)
            z = lerp(z0, 1.7272, 1 - (1 - v) ** 1.35)
            off = (0.0016 if lv == 0 else 0.0062 + 0.0035 * math.sin(v * math.pi)) + (0.0011 * math.sin(phi * 31 + v * 4) + 0.0007 * math.sin(phi * 57 - v * 9)) * (lv > 0) * min(1, lv / 3)
            if lv == levels - 1:
                off = 0.008
            p = head_point(phi, z, off, face=False)
            if lv == levels - 1:
                p.z = 1.7345
            ring.append(p)
        rings.append(ring)
    loft(cap, rings, head_w)
    top = [rings[-1], [V((p.x * 0.6, p.y * 0.6, 1.7375)) for p in rings[-1]], [V((p.x * 0.05, p.y * 0.05, 1.7388)) for p in rings[-1]]]
    loft(cap, top, lambda *a: {'head': 1})
    parts = [cap]

    hp = Part('hairtail', 3, 'hair', 1.0)
    cord = Part('haircord', 2, 'cord', 2.0)
    if not old:
        # high ponytail
        strand(hp, [(0, 0.030, 1.715), (0, 0.055, 1.745), (0, 0.085, 1.752)], [0.026, 0.022, 0.019], 12, 1, lambda *a: {'head': 1})
        strand(hp, [(0, 0.075, 1.752), (0, 0.125, 1.752), (0, 0.160, 1.705), (0, 0.170, 1.62), (0.008, 0.168, 1.52), (0.004, 0.158, 1.43), (0.0, 0.150, 1.37)],
               [(.020, .018), (.038, .030), (.046, .030), (.044, .024), (.036, .018), (.022, .011), (.002, .002)], 14, 2)
        for k in range(16):
            dx = rnd.uniform(-0.045, 0.045)
            ln = rnd.uniform(1.39, 1.56)
            dy = rnd.uniform(-0.016, 0.020)
            strand(hp, [(dx * 0.25, 0.085, 1.750), (dx * 0.8, 0.145 + dy * 0.5, 1.728), (dx * 1.5, 0.172 + dy, 1.63), (dx * 1.3, 0.168 + dy, (1.63 + ln) / 2), (dx * 0.8, 0.158 + dy, ln)],
                   [(.003, .002), (.0075, .004), (.0065, .0035), (.004, .0025), (.0004, .0004)], 3, k + 20)
        for k, (dx, ln) in enumerate(((0.028, 1.48), (-0.026, 1.44), (0.012, 1.53))):
            strand(hp, [(dx * 0.3, 0.09, 1.748), (dx, 0.150, 1.725), (dx * 1.7, 0.182, 1.63), (dx * 1.5, 0.178, (1.63 + ln) / 2), (dx * 1.2, 0.170, ln)],
                   [(.010, .008), (.018, .011), (.015, .009), (.009, .006), (.001, .001)], 8, k)
        loft(cord, tube_rings([(0, 0.066, 1.744), (0, 0.074, 1.750), (0, 0.086, 1.754), (0, 0.094, 1.754)], [.0215, .025, .025, .0215], 14, hint=UP), lambda *a: {'head': 1})
        for s in (1, -1):   # face-framing side locks
            strand(hp, [head_point(s * 0.55, 1.708, 0.006, False), head_point(s * 0.98, 1.672, 0.011, False),
                        head_point(s * 1.20, 1.625, 0.012, False), head_point(s * 1.19, 1.570, 0.012, False),
                        head_point(s * 1.08, 1.522, 0.016, False)],
                   [(.010, .003), (.012, .0038), (.010, .0035), (.0065, .003), (.001, .001)], 8, 4 + s, side_lock_w(sd(s)), hint=V((s, 0, 0)))
            for k, (dphi, zz) in enumerate(((0.06, 1.545), (-0.07, 1.560), (0.02, 1.585))):
                strand(hp, [head_point(s * (0.7 + dphi), 1.700, 0.008, False), head_point(s * (1.12 + dphi), 1.655, 0.015 + 0.002 * k, False),
                            head_point(s * (1.22 + dphi), 1.610, 0.016 + 0.002 * k, False), head_point(s * (1.13 + 2 * dphi), zz, 0.017, False)],
                       [(.004, .0018), (.0055, .002), (.004, .0016), (.0006, .0006)], 4, 9 + k, side_lock_w(sd(s)), hint=V((s, 0, 0)))
        for k, (ph, z1) in enumerate(((0.12, 1.668), (-0.34, 1.655), (-0.62, 1.645))):
            strand(hp, [head_point(ph + 0.25, 1.710, 0.004, False), head_point(ph + 0.05, 1.694, 0.012, False), head_point(ph - 0.12, z1, 0.011, False)],
                   [(.008, .0026), (.007, .0022), (.0006, .0006)], 6, k, lambda p, *a: {'head': 1})
            for q in (-0.07, 0.06):
                strand(hp, [head_point(ph + 0.20 + q, 1.712, 0.005, False), head_point(ph + 0.02 + q, 1.695, 0.0125, False), head_point(ph - 0.16 + 2 * q, z1 - 0.004, 0.012, False)],
                       [(.0045, .0014), (.0038, .0012), (.0004, .0004)], 3, k, lambda p, *a: {'head': 1})
    else:
        # silver mane, loosely tied low
        strand(hp, [(0, 0.070, 1.675), (0, 0.108, 1.63), (0, 0.130, 1.56), (0, 0.142, 1.49), (0, 0.155, 1.42), (0.0, 0.158, 1.34), (0, 0.150, 1.27)],
               [(.050, .034), (.048, .030), (.028, .022), (.052, .030), (.048, .024), (.030, .016), (.002, .002)], 16, 5)
        loft(cord, tube_rings([(0, 0.1265, 1.578), (0, 0.130, 1.563), (0, 0.133, 1.548)], [(.046, .036), (.044, .035), (.046, .036)], 14, hint=FWD), hair_w)
        for k in range(9):
            phi = 1.25 + k * (2 * math.pi - 2.5) / 8
            st = head_point(phi, 1.70, 0.004, False)
            mid = head_point(phi + rnd.uniform(-.1, .1), 1.64, 0.026, False)
            end = head_point(phi + rnd.uniform(-.2, .2), rnd.uniform(1.53, 1.575), rnd.uniform(0.034, 0.05), False)
            strand(hp, [st, mid, end], [(.020, .008), (.021, .008), (.001, .001)], 8, k, lambda p, *a: {'head': 1}, hint=(mid - V((0, 0, mid.z))))
        for s in (1, -1):
            strand(hp, [head_point(s * 0.2, 1.712, 0.006, False), head_point(s * 0.75, 1.69, 0.020, False), head_point(s * 1.18, 1.648, 0.022, False),
                        head_point(s * 1.5, 1.58, 0.030, False), head_point(s * 1.55, 1.50, 0.032, False)],
                   [(.012, .006), (.017, .007), (.015, .007), (.010, .005), (.001, .001)], 8, s, lambda p, *a: {'head': 1}, hint=V((s, 0, 0.2)))
        # topknot stub
        strand(hp, [(0, 0.038, 1.722), (0, 0.062, 1.748), (0, 0.090, 1.762), (0, 0.118, 1.764), (0, 0.142, 1.755)], [.024, .019, .023, .018, .005], 12, 7, lambda *a: {'head': 1})
        loft(cord, tube_rings([(0, 0.055, 1.741), (0, 0.062, 1.748), (0, 0.070, 1.753)], [.0215, .0225, .0215], 14, hint=UP), lambda *a: {'head': 1})
        for k in range(12):
            dx = rnd.uniform(-0.05, 0.05)
            ln = rnd.uniform(1.28, 1.46)
            strand(hp, [(dx * 0.3, 0.110, 1.62), (dx, 0.150 + rnd.uniform(-.01, .02), 1.53), (dx * 1.2, 0.168 + rnd.uniform(-.012, .016), 1.45), (dx * 0.8, 0.160 + rnd.uniform(-.012, .016), ln)],
                   [(.004, .003), (.0085, .0045), (.006, .0035), (.0004, .0004)], 3, k + 30)
        # beard and moustache
        beard = Part('beard', 3, 'hair', 1.3)
        rows = []
        for lv in range(10):
            v = lv / 9
            line = []
            for i in range(45):
                q = i / 44 * 2 - 1
                phi = q * 1.28
                ztop = table([(0, 1.5315), (0.20, 1.533), (0.34, 1.548), (0.7, 1.553), (1.0, 1.575), (1.28, 1.615)], abs(phi))[0]
                z = lerp(1.5005, ztop, v)
                off = 0.0015 + 0.0085 * math.sin(min(1, v * 1.15) * math.pi) * (1 - 0.5 * q * q) + 0.0014 * math.sin(i * 2.3 + lv * 0.5) * math.sin(v * math.pi)
                p = head_point(phi, z, off)
                if lv == 0:
                    p = head_point(phi, 1.501, 0.002) + V((0, 0.006, -0.012 * (1 - q * q)))
                line.append(p)
            rows.append(line)
        loft(beard, rows, lambda p, *a: {'head': 1}, closed=False)
        for k in range(28):
            phi = rnd.uniform(-1.0, 1.0)
            z = rnd.uniform(1.503, 1.522 + 0.028 * smooth(0.3, 0.9, abs(phi)))
            p0 = head_point(phi, z, 0.006)
            p1 = head_point(phi * 0.95, z - 0.010, 0.012)
            p2 = head_point(phi * 0.9, max(1.500, z - 0.022), 0.008) + V((0, -0.002, -0.006 - 0.008 * (1 - abs(phi))))
            strand(beard, [p0, p1, p2], [(.0032, .0022), (.0026, .0018), (.0003, .0003)], 2, k, lambda *a: {'head': 1}, hint=V((p0.x, p0.y, 0)), rows=6)
        for s in (1, -1):
            strand(beard, [V((s * 0.002, -0.0905, 1.5610)), V((s * 0.016, -0.090, 1.5585)), V((s * 0.028, -0.084, 1.5490)), V((s * 0.036, -0.077, 1.533))],
                   [(.0045, .004), (.0052, .0044), (.0036, .003), (.0005, .0005)], 8, s, lambda *a: {'head': 1}, hint=V((0, -1, 0)))
            strand(beard, [head_point(s * 0.12, 1.630, 0.006), head_point(s * 0.36, 1.6365, 0.0075), head_point(s * 0.60, 1.633, 0.004)],
                   [(.0036, .003), (.0046, .0033), (.0006, .0006)], 8, s, lambda *a: {'head': 1})
        parts.append(beard)
    flyaways(cap, spec, rnd)
    parts += [hp, cord]
    return parts


# --------------------------------------------------------------------------- extras
def flyaways(part, spec, rnd):
    """Many thin locks lying over the cap so the hair reads as strands, not a shell."""
    head_only = lambda p, *a: {'head': 1}
    old = spec['old']
    for i in range(38 if not old else 20):
        phi = -math.pi + 2 * math.pi * (i + rnd.uniform(-.3, .3)) / (38 if not old else 20)
        z0 = hairline(phi, old) + rnd.uniform(0.004, 0.016)
        start = head_point(phi, z0, 0.0065, False)
        mid = head_point(phi + (math.pi - abs(phi)) * 0.16 * (1 if phi > 0 else -1), lerp(z0, 1.724, 0.55), rnd.uniform(0.012, 0.015), False)
        end = V((0, 0.052, 1.738)) if not old else head_point(math.copysign(2.7, phi), lerp(z0, 1.66, 0.5), 0.014, False)
        end = mid.lerp(end, 0.75) + V((0, 0, 0.004))
        w = rnd.uniform(.0030, .0052)
        strand(part, [start, mid, end], [(.0006, .0005), (w, .0011), (.0006, .0004)], 2, i, head_only, hint=V((start.x, start.y, 0.2)), rows=10)


def side_lock_w(n):
    def w(p, *a):
        if p.z > 1.665:
            return {'head': 1}
        if p.z > 1.59:
            return mix_w({'head': 1}, {'lock1_' + n: 1}, smooth(1.665, 1.60, p.z))
        return mix_w({'lock1_' + n: 1}, {'lock2_' + n: 1}, smooth(1.61, 1.54, p.z))
    return w


def kataginu(spec):
    """Sleeveless vest with stiff flared shoulder wings (rival silhouette)."""
    b = spec['bulk']
    parts = []
    body = Part('kataginu', 1, 'vest', 1.1)
    for s in (1, -1):
        rows = []
        zs = [1.06, 1.09, 1.12, 1.16, 1.20, 1.24, 1.28, 1.31, 1.34, 1.37, 1.40, 1.43, 1.452, 1.475]
        for z in zs:
            t = smooth(1.06, 1.47, z)
            line = []
            # panel from front edge round the side to back centre
            phi0 = lerp(0.30, 0.62, t)
            for i in range(23):
                q = i / 22
                phi = s * lerp(phi0, math.pi, q)
                p = torso_point(phi, z, 0.017 + 0.006 * smooth(1.30, 1.45, z), b)
                flare = smooth(1.28, 1.47, z) * math.sin(clamp(q * 1.15 - 0.02) * math.pi) ** 1.3
                p.x += s * 0.088 * flare
                p.z += 0.030 * flare * smooth(1.33, 1.47, z)
                line.append(p)
            rows.append(line)
        top = []
        for i in range(23):
            q = i / 22
            ph = s * lerp(0.95, math.pi, q)
            top.append(torso_point(ph, 1.49, 0.012, b))
        rows.append(top)

        def wf(p, *a, s=s):
            w = torso_w(p)
            k = smooth(0.16, 0.27, abs(p.x))
            return mix_w(w, {'shoulder_' + sd(s): 0.75, 'chest': 0.25}, k) if p.z > 1.3 else w
        loft(body, rows, wf, closed=False, flip=None)
        edge = [r[0] for r in rows]
        ribbon(body, edge, 0.022, 0.004, radial, torso_w, 14)
    parts.append(body)
    return parts


def armor(spec):
    """Leather gauntlet + lamellar shoulder guard on the rival's left arm; player gets a leather wrist guard."""
    parts = []
    s = 1
    n = sd(s)
    out, front = limb_frame(s)
    sh, d = shoulder_pos(s), arm_dir(s)
    b = spec['bulk']
    kote = Part('kote', 2, 'lamellar' if spec['old'] else 'leather', 1.5)
    start = L_UPPER + (0.015 if spec['old'] else 0.10)
    end = L_UPPER + L_FORE - 0.008
    rows, ts = [], []
    N = 26
    for i in range(N):
        t = lerp(start, end, i / (N - 1))
        r = table([(L_UPPER, .047, .045), (0.35, .050, .045), (0.43, .040, .036), (0.54, .032, .027)], t)
        ridge = 1 + (0.07 if (i % 5 in (1, 2) and spec['old']) else 0) + (0.10 if i in (0, 1, N - 2, N - 1) else 0)
        rows.append(arm_ring(s, t, r[0] * ridge, r[1] * ridge, 28))
        ts.append(t)
    loft(kote, rows, lambda p, i, j: arm_weight(s, ts[i]))
    parts.append(kote)
    if spec['old']:
        f, a, pn = hand_frame(s)
        wr = wrist_pos(s)
        tek = Part('tekko', 2, 'leather', 1.5)
        rows = []
        for t, hw in ((-0.012, .028), (0.02, .038), (0.055, .043), (0.085, .040)):
            rows.append([wr + f * t + a * (hw * (i / 4 * 2 - 1)) - pn * (0.021 - 0.009 * (i / 4 * 2 - 1) ** 2) for i in range(5)])
        loft(tek, rows, lambda p, i, j: {'hand_l': 1}, closed=False)
        parts.append(tek)
        sode = Part('sode', 2, 'lamellar', 1.5)
        rows = []
        for i in range(25):
            t = lerp(-0.015, 0.215, i / 24)
            c = sh + d * t
            step = (0.0, 0.0035, 0.0065, 0.009, -0.002, -0.002)[i % 6]
            r = 0.086 * b + 0.018 * (i / 24) + step
            line = []
            for j in range(21):
                an = math.radians(-78 + 156 * j / 20)
                line.append(c + out * (math.cos(an) * r + 0.012) + front * (math.sin(an) * r))
            rows.append(line)

        def wf(p, i, j):
            t = lerp(-0.015, 0.215, i / 24)
            return mix_w({'shoulder_l': 0.7, 'chest': 0.3}, {'upperarm_l': 1}, smooth(-0.02, 0.12, t))
        loft(sode, rows, wf, closed=False)
        parts.append(sode)
    return parts


HEAD_PARTS = ('head', 'eyes', 'lids', 'ears', 'haircap', 'hairtail', 'haircord', 'beard')


def slim_head(parts):
    """Scale the whole head (after painting, so textures stay registered) to sit right on the body."""
    for part in parts:
        if part.name in HEAD_PARTS:
            for i, v in enumerate(part.verts):
                k = smooth(1.30, 1.47, v.z) if part.name in ('hairtail', 'haircord') else 1.0
                t = V((v.x * 0.915, 0.006 + (v.y - 0.006) * 0.945, 1.520 + (v.z - 1.520) * 0.945))
                part.verts[i] = v.lerp(t, k)


def build(kind):
    spec = SPECS[kind]
    parts = [torso(spec)] + collars(spec) + sleeves(spec) + hands(spec) + [obi(spec)] + hakama_legs(spec) \
        + legs_feet(spec) + head(spec) + hair(spec) + armor(spec)
    if spec['kataginu']:
        parts += kataginu(spec)
    return parts
