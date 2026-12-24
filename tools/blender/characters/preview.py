"""Rendering helpers and contact sheets."""
import math, os
import bpy
import numpy as np
from mathutils import Vector


def setup(engine='BLENDER_EEVEE_NEXT', res=(360, 480), bg=(0.42, 0.43, 0.45), samples=24):
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    w = sc.world or bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bgn = w.node_tree.nodes['Background']
    bgn.inputs['Color'].default_value = (*[c ** 2.2 for c in bg], 1)
    bgn.inputs['Strength'].default_value = 1.0
    sc.eevee.taa_render_samples = samples
    if not any(o.type == 'LIGHT' for o in sc.collection.objects):
        for name, rot, e in (('key', (48, 0, 32), 2.8), ('fill', (68, 0, -55), 1.1), ('rim', (55, 0, 180), 2.2)):
            li = bpy.data.lights.new(name, 'SUN')
            li.energy = e
            li.angle = 0.2
            o = bpy.data.objects.new(name, li)
            o.rotation_euler = [math.radians(a) for a in rot]
            sc.collection.objects.link(o)


def camera(target, azim, elev, dist, lens=70, ortho=None):
    """azim 0 = straight in front of a character facing -Y."""
    sc = bpy.context.scene
    cam = bpy.data.objects.get('cam')
    if cam is None:
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam)
    a, e = math.radians(azim), math.radians(elev)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    sc.camera = cam


def shot(tmpdir):
    path = os.path.join(tmpdir, '_shot.png')
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()   # top-down rows


def save(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new('sheet', w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr[::-1]
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


_FONT = {}
_GLYPHS = "A=01110,10001,11111,10001,10001 B=11110,10001,11110,10001,11110 C=01111,10000,10000,10000,01111 D=11110,10001,10001,10001,11110 E=11111,10000,11110,10000,11111 F=11111,10000,11110,10000,10000 G=01111,10000,10011,10001,01111 H=10001,10001,11111,10001,10001 I=11111,00100,00100,00100,11111 J=00111,00010,00010,10010,01100 K=10001,10010,11100,10010,10001 L=10000,10000,10000,10000,11111 M=10001,11011,10101,10001,10001 N=10001,11001,10101,10011,10001 O=01110,10001,10001,10001,01110 P=11110,10001,11110,10000,10000 Q=01110,10001,10101,10010,01101 R=11110,10001,11110,10010,10001 S=01111,10000,01110,00001,11110 T=11111,00100,00100,00100,00100 U=10001,10001,10001,10001,01110 V=10001,10001,10001,01010,00100 W=10001,10001,10101,11011,10001 X=10001,01010,00100,01010,10001 Y=10001,01010,00100,00100,00100 Z=11111,00010,00100,01000,11111 0=01110,10011,10101,11001,01110 1=00100,01100,00100,00100,01110 2=11110,00001,01110,10000,11111 3=11110,00001,00110,00001,11110 4=10010,10010,11111,00010,00010 5=11111,10000,11110,00001,11110 6=01110,10000,11110,10001,01110 7=11111,00010,00100,01000,01000 8=01110,10001,01110,10001,01110 9=01110,10001,01111,00001,01110 .=00000,00000,00000,00000,00100 -=00000,00000,11111,00000,00000 _=00000,00000,00000,00000,11111"


def label(arr, text, x=6, y=6, s=2):
    if not _FONT:
        for tok in _GLYPHS.split():
            _FONT[tok[0]] = tok[2:].split(',')
    for ch in text.upper():
        g = _FONT.get(ch)
        if g:
            for r, row in enumerate(g):
                for c, b in enumerate(row):
                    if b == '1' and x + 6 * s < arr.shape[1]:
                        arr[y + r * s:y + (r + 1) * s, x + c * s:x + (c + 1) * s] = 1.0
        x += 6 * s
    return arr


def grid(cells, cols):
    h, w = cells[0].shape[:2]
    rows = (len(cells) + cols - 1) // cols
    out = np.full((rows * h + (rows - 1) * 3, cols * w + (cols - 1) * 3, 3), 0.12, np.float32)
    for i, c in enumerate(cells):
        r, k = divmod(i, cols)
        out[r * (h + 3):r * (h + 3) + h, k * (w + 3):k * (w + 3) + w] = c
    return out


def turnaround(path, tmpdir, name):
    """front / side / three-quarter / back, face close-ups, details."""
    cells = []
    setup(res=(460, 900))
    for az, lab in ((0, 'front'), (90, 'left'), (35, 'quarter'), (180, 'back'), (-90, 'right')):
        camera((0, 0, 0.89), az, 4, 5.0, ortho=1.90)
        cells.append(label(shot(tmpdir), name + ' ' + lab))
    save(grid(cells, 5), path + '_body.png')
    cells = []
    setup(res=(600, 600))
    for az, el in ((0, 2), (32, 4), (90, 2), (150, 10)):
        camera((0, 0.02, 1.615), az, el, 1.3, lens=150)
        cells.append(shot(tmpdir))
    save(grid(cells, 4), path + '_face.png')
    cells = []
    for tgt, az, el, dist in (((0.29, -0.02, 0.92), 20, 10, 1.0), ((0, 0, 1.35), 30, 12, 1.9), ((0, 0, 0.85), -30, 10, 2.4), ((0, 0, 0.15), 30, 25, 1.4)):
        camera(tgt, az, el, dist, lens=80)
        cells.append(shot(tmpdir))
    save(grid(cells, 4), path + '_detail.png')
