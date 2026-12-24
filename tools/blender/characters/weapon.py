"""Katana and scabbard. Weapon space (Blender): origin = right-hand grip centre, blade +Z, edge -Y."""
import math
import numpy as np
from mathutils import Vector
from common import *
import paint, mesh

TSUKA = (-0.205, 0.050)
BLADE_BASE, BLADE_TIP = 0.063, 0.763
SORI = 0.022
LEFT_GRIP = 0.135      # left hand centre below the right one


def curve(z):
    t = max(0.0, (z - BLADE_BASE) / (BLADE_TIP - BLADE_BASE))
    return SORI * t * t


def ellipse(z, rx, ry, n, cy=0.0, power=1.0):
    out = []
    for j in range(n):
        a = 2 * math.pi * j / n
        s, c = math.sin(a), math.cos(a)
        out.append(V((math.copysign(abs(s) ** power, s) * rx, cy + math.copysign(abs(c) ** power, c) * ry, z)))
    return out


def rigid(*a):
    return {}


def blade_parts():
    steel = Part('blade', 4, 'steel', 1.0)
    rings = []
    N = 44
    for i in range(N):
        z = lerp(BLADE_BASE - 0.004, BLADE_TIP, i / (N - 1))
        t = (z - BLADE_BASE) / (BLADE_TIP - BLADE_BASE)
        w = lerp(0.0320, 0.0225, clamp(t))
        th = lerp(0.0072, 0.0050, clamp(t))
        cy = curve(z)
        edge, spine = -w / 2 + cy, w / 2 + cy
        kiss = smooth(0.930, 1.0, t)
        edge = lerp(edge, spine - 0.0006, kiss ** 1.6)
        th *= 1 - 0.85 * kiss ** 2
        mid = lerp(edge, spine, 0.62)
        ew = spine - edge
        rings.append([V((0, edge, z)), V((th * 0.34, edge + ew * 0.28, z)), V((th / 2, mid, z)), V((th * 0.34, spine, z)),
                      V((0, spine + 0.0009 * (1 - kiss), z)), V((-th * 0.34, spine, z)), V((-th / 2, mid, z)), V((-th * 0.34, edge + ew * 0.28, z))])
    loft(steel, rings, rigid)
    hab = Part('habaki', 4, 'brass', 1.6)
    loft(hab, [ellipse(z, rx, ry, 16, 0.0, 0.7) for z, rx, ry in ((0.060, .0058, .0175), (0.090, .0048, .0168), (0.092, .0042, .0162))], rigid)
    return [steel, hab]


def katana_parts():
    parts = blade_parts()
    tsuba = Part('tsuba', 4, 'iron', 2.0)
    rows = []
    for z, r in ((0.0500, .004), (0.0500, .030), (0.0502, .0365), (0.0535, .0388), (0.0570, .0365), (0.0572, .030), (0.0572, .004)):
        rows.append([V((math.sin(a) * r * (0.96 + 0.04 * math.cos(4 * a)), math.cos(a) * r * (1.0 + 0.045 * math.cos(4 * a)), z))
                     for a in (2 * math.pi * j / 40 for j in range(40))])
    loft(tsuba, rows, rigid)
    seppa = Part('seppa', 4, 'brass', 2.0)
    for z0 in (0.0468, 0.0572):
        loft(seppa, [ellipse(z, rx, ry, 20) for z, rx, ry in ((z0, .006, .012), (z0, .0120, .0205), (z0 + 0.0030, .0120, .0205), (z0 + 0.003, .006, .012))], rigid)
    grip = Part('tsuka', 4, 'wrap', 1.8)
    rows = []
    for i in range(52):
        z = lerp(TSUKA[0], TSUKA[1] - 0.012, i / 51)
        waist = 1 - 0.07 * math.sin((z - TSUKA[0]) / (TSUKA[1] - TSUKA[0]) * math.pi)
        rows.append(ellipse(z, .0135 * waist, .0183 * waist, 24, 0.0, 0.85))
    loft(grip, rows, rigid)
    fit = Part('fuchi', 4, 'iron', 2.0)
    loft(fit, [ellipse(z, rx, ry, 24, 0, 0.85) for z, rx, ry in ((0.036, .0140, .0188), (0.038, .0150, .0198), (0.0466, .0150, .0200), (0.047, .006, .012))], rigid)
    loft(fit, [ellipse(z, rx, ry, 24, 0, 0.85) for z, rx, ry in ((-0.228, .001, .002), (-0.226, .011, .015), (-0.219, .0142, .019), (-0.205, .0140, .0188), (-0.202, .012, .017))], rigid)
    men = Part('menuki', 4, 'brass', 3.0)
    for s, z in ((1, -0.035), (-1, -0.150)):
        rows = []
        for k, (dz, ry, x) in enumerate(((-0.020, .001, .0128), (-0.012, .005, .0142), (0.0, .0038, .0148), (0.012, .0056, .0142), (0.020, .001, .0128))):
            rows.append([V((s * (x + 0.0015 * math.cos(a)), math.sin(a) * ry + 0.002 * (k % 2), z + dz)) for a in (2 * math.pi * j / 8 for j in range(8))])
        loft(men, rows, rigid)
    return parts + [tsuba, seppa, grip, fit, men]


def saya_parts():
    body = Part('saya', 5, 'lacquer', 1.0)
    rows = []
    zs = [0.0605, 0.062] + [lerp(0.064, BLADE_TIP + 0.016, i / 40) for i in range(41)] + [BLADE_TIP + 0.022]
    for i, z in enumerate(zs):
        t = clamp((z - 0.06) / (BLADE_TIP - 0.04))
        rx, ry = lerp(.0112, .0090, t), lerp(.0222, .0168, t)
        if i == 0:
            rx, ry = .007, .018
        if i >= len(zs) - 1:
            rx, ry = .003, .006
        rows.append(ellipse(z, rx, ry, 28, curve(z), 0.9))
    loft(body, rows, rigid)
    horn = Part('koiguchi', 5, 'horn', 2.0)
    for z0, z1, k in ((0.0602, 0.078, 1.0), (BLADE_TIP - 0.020, BLADE_TIP + 0.020, 0.84)):
        loft(horn, [ellipse(z, .0118 * k * f, .0230 * k * f, 28, curve(z), 0.9) for z, f in ((z0, .97), (z0 + 0.003, 1.02), (z1 - 0.003, 1.02), (z1, .97))], rigid)
    path = [V((.0105, 0.004, 0.132)), V((.0185, 0.004, 0.142)), V((.0185, 0.004, 0.158)), V((.0105, 0.004, 0.170))]
    loft(horn, tube_rings(path, [.004, .0052, .0052, .004], 10, hint=V((0, 1, 0))), rigid)
    cord = Part('sageo', 5, 'cord', 2.0)

    def rope(pts, r=0.0036, n=24):
        path = resample(pts, n)
        loft(cord, tube_rings(path, [r] * n, 8, hint=V((0, 0, 1))), rigid)
    rope([(.0188, .004, .150), (.022, .022, .160), (.012, .034, .185), (-.010, .032, .200), (-.017, .004, .206), (-.010, -.026, .212), (.010, -.027, .222), (.016, .000, .232),
          (.012, .027, .244), (-.012, .028, .256), (-.016, .004, .262)])
    rope([(.0188, .002, .150), (.026, -.004, .175), (.028, .018, .240), (.022, .046, .300), (.018, .050, .350), (.020, .030, .385), (.016, .012, .350), (.015, .019, .270), (.019, .008, .175), (.019, .004, .150)], n=36)
    return [body, horn, cord]


def p_steel(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    t = np.clip((z - BLADE_BASE) / (BLADE_TIP - BLADE_BASE), 0, 1)
    w = 0.032 + (0.0225 - 0.032) * t
    q = (y - SORI * t * t + w / 2) / w          # 0 = edge, 1 = spine
    c = paint.fill(n, (0.62, 0.64, 0.68))
    hamon = 0.30 + 0.055 * np.sin(z * 190) + 0.03 * np.sin(z * 71 + 1.3) + (noise(z * 260, y * 200) - 0.5) * 0.09
    temper = sstep(0.035, -0.035, q - hamon)
    c = paint.mix(c, (0.86, 0.88, 0.90), temper)
    c = paint.mix(c, (0.95, 0.96, 0.97), paint.G(q - hamon, 0.03) * 0.7)
    c = paint.shade(c, 1 - 0.20 * sstep(0.58, 0.66, q) + (noise(z * 900, y * 3000, x * 3000) - 0.5) * 0.07 + (noise(z * 30, y * 600) - 0.5) * 0.06)
    g['m'] = np.ones(n)
    g['r'] = 0.22 + 0.16 * temper + 0.06 * noise(z * 400, y * 900)
    g['AO'] = np.ones(n)
    paint.bump(g, (noise(z * 700, y * 2500) - 0.5) * 0.00002)
    return c


def p_brass(g, sp, n):
    P = g['P']
    nz = noise(P[:, 0] * 600, P[:, 1] * 600, P[:, 2] * 600)
    g['m'] = np.ones(n)
    g['r'] = 0.30 + 0.25 * nz
    paint.bump(g, 0.00025 * nz)
    return paint.shade(paint.fill(n, (0.78, 0.60, 0.26)), 0.75 + 0.45 * nz)


def p_iron(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    nz = noise(x * 420, y * 420, z * 420)
    g['m'] = np.full(n, 0.85)
    g['r'] = 0.42 + 0.3 * nz
    r, a = np.hypot(x, y), np.arctan2(x, y)
    inlay = (z > 0.045) * (z < 0.062) * sstep(0.0018, 0.0008, np.abs(r - 0.027 - 0.004 * np.sin(a * 6)))
    paint.bump(g, 0.0004 * nz + 0.0006 * inlay)
    c = paint.shade(paint.fill(n, (0.13, 0.12, 0.115)), 0.6 + 0.8 * nz)
    return paint.mix(c, (0.66, 0.50, 0.22), inlay)


def p_wrap(g, sp, n):
    """Diamond silk wrapping over white ray skin."""
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    u = g['UV'][:, 0] * 4.0
    v = z / 0.034
    d1, d2 = np.mod(u + v, 1.0), np.mod(u - v, 1.0)
    cord1, cord2 = np.abs(d1 - 0.5) < 0.34, np.abs(d2 - 0.5) < 0.34
    cord = cord1 | cord2
    top = np.where(cord1, d1, d2)
    profile = np.sqrt(np.clip(1 - ((top - 0.5) / 0.34) ** 2, 0, 1))
    skin = paint.fill(n, (0.82, 0.78, 0.66))
    pebbles = noise(x * 900, y * 900, z * 900)
    skin = paint.shade(skin, 0.7 + 0.55 * pebbles)
    silk = paint.shade(paint.fill(n, (0.075, 0.070, 0.085)), 0.55 + 0.9 * profile + 0.25 * np.sin(top * 75))
    g['r'] = np.where(cord, 0.72, 0.5)
    paint.bump(g, np.where(cord, 0.0013 * profile + 0.00015 * np.sin(top * 75), 0.00035 * pebbles))
    return np.where(cord[:, None], silk, skin)


def p_lacquer(g, sp, n):
    P = g['P']
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    c = paint.fill(n, (0.045, 0.028, 0.030))
    speck = noise(x * 1400, y * 1400, z * 1400)
    c = paint.mix(c, (0.45, 0.10, 0.07), sstep(0.77, 0.87, speck) * 0.6)
    c = paint.mix(c, (0.70, 0.55, 0.25), paint.G(z - 0.30, 0.0025) + paint.G(z - 0.312, 0.0012))
    g['r'] = 0.16 + 0.12 * noise(x * 90, y * 90, z * 30)
    return c


def p_horn(g, sp, n):
    P = g['P']
    g['r'] = np.full(n, 0.24)
    return paint.shade(paint.fill(n, (0.085, 0.070, 0.060)), 0.7 + 0.8 * noise(P[:, 0] * 300, P[:, 1] * 300, P[:, 2] * 40))


paint.PAINTERS.update({'steel': p_steel, 'brass': p_brass, 'iron': p_iron, 'wrap': p_wrap, 'lacquer': p_lacquer, 'horn': p_horn})
SPEC = {'accent': (0.50, 0.08, 0.07)}


def build(name, texdir):
    """name: 'katana' or 'scabbard'. Returns an unskinned object in weapon space."""
    parts, mi = (katana_parts(), 4) if name == 'katana' else (saya_parts(), 5)
    for p in parts:
        p.mat = mi
    paint.bake_ao(parts, 32, 0.05)
    base, nrm, orm = paint.paint_atlas(parts, SPEC, mi)
    mat = mesh.make_material(name, mesh.make_image(name + '_basecolor', base, texdir),
                             mesh.make_image(name + '_normal', nrm, texdir, True), mesh.make_image(name + '_orm', orm, texdir, True), 0.5)
    for p in parts:
        p.mat = 0
    ob, _ = mesh.mesh_object(name, parts, [mat])
    ob.data.set_sharp_from_angle(angle=math.radians(38))
    return ob, sum(p.tris() for p in parts)
