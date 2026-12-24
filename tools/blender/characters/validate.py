"""Independent checks of the exported files: parses the GLBs directly, then re-imports them in a fresh scene."""
import json, math, os, struct
import numpy as np
import skin

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
TWO_HANDED = ['idle_ready', 'walk_f', 'walk_b', 'strafe_l', 'strafe_r', 'run_f', 'guard_start', 'guard_loop', 'guard_hit',
              'slash_1', 'slash_2', 'slash_3', 'heavy_slash', 'thrust', 'parry', 'parried', 'hit_front', 'hit_back',
              'dodge_b', 'dodge_l', 'dodge_r', 'kick']
REQUIRED = TWO_HANDED + ['idle_sheathed', 'draw', 'sheathe', 'stagger', 'death_front', 'death_back', 'victory']


class GLB:
    def __init__(self, path):
        data = open(path, 'rb').read()
        assert data[:4] == b'glTF'
        jlen = struct.unpack_from('<I', data, 12)[0]
        self.j = json.loads(data[20:20 + jlen])
        self.bin = data[20 + jlen + 8:]
        self.parent = {}
        for i, n in enumerate(self.j['nodes']):
            for c in n.get('children', []):
                self.parent[c] = i
        self.byname = {n.get('name'): i for i, n in enumerate(self.j['nodes'])}

    def acc(self, i):
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        dt, nc = CT[a['componentType']], NC[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        size = dt().itemsize * nc
        stride = v.get('byteStride', size)
        if stride == size:
            out = np.frombuffer(self.bin, dt, a['count'] * nc, off).reshape(a['count'], nc)
        else:
            out = np.stack([np.frombuffer(self.bin, dt, nc, off + k * stride) for k in range(a['count'])])
        out = out.astype(np.float64)
        if a.get('normalized'):
            out /= np.iinfo(dt).max
        return out

    def channels(self, anim):
        out = {}
        for c in anim['channels']:
            s = anim['samplers'][c['sampler']]
            out[(self.j['nodes'][c['target']['node']]['name'], c['target']['path'])] = (self.acc(s['input'])[:, 0], self.acc(s['output']))
        return out

    def world(self, name, ch, t, cache):
        if name in cache:
            return cache[name]
        i = self.byname[name]
        n = self.j['nodes'][i]
        val = {'translation': n.get('translation', [0, 0, 0]), 'rotation': n.get('rotation', [0, 0, 0, 1]), 'scale': n.get('scale', [1, 1, 1])}
        for p in val:
            if (name, p) in ch:
                ts, vs = ch[(name, p)]
                k = int(np.searchsorted(ts, t - 1e-4))
                val[p] = vs[min(k, len(vs) - 1)]
        x, y, z, w = np.array(val['rotation']) / np.linalg.norm(val['rotation'])
        m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(val['scale'])
        m[:3, 3] = val['translation']
        if i in self.parent:
            m = self.world(self.j['nodes'][self.parent[i]]['name'], ch, t, cache) @ m
        cache[name] = m
        return m


def png_size(glb, image):
    v = glb.j['bufferViews'][image['bufferView']]
    head = glb.bin[v.get('byteOffset', 0):v.get('byteOffset', 0) + 24]
    assert head[:8] == b'\x89PNG\r\n\x1a\n'
    return struct.unpack('>II', head[16:24])


def mesh_report(path, lines, fails):
    g = GLB(path)
    name = os.path.basename(path)
    tris, verts, worst_sum, worst_inf = 0, 0, 0.0, 0
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for mesh in g.j.get('meshes', []):
        for pr in mesh['primitives']:
            tris += g.j['accessors'][pr['indices']]['count'] // 3
            pos = g.acc(pr['attributes']['POSITION'])
            verts += len(pos)
            lo, hi = np.minimum(lo, pos.min(0)), np.maximum(hi, pos.max(0))
            assert 'TEXCOORD_0' in pr['attributes'] and 'NORMAL' in pr['attributes'] and 'TANGENT' in pr['attributes']
            if 'WEIGHTS_0' in pr['attributes']:
                w = g.acc(pr['attributes']['WEIGHTS_0'])
                worst_sum = max(worst_sum, np.abs(w.sum(1) - 1).max())
                worst_inf = max(worst_inf, int((w > 0).sum(1).max()))
                assert 'WEIGHTS_1' not in pr['attributes']
                jn = g.acc(pr['attributes']['JOINTS_0'])
                assert jn.max() < len(g.j['skins'][0]['joints'])
    joints = len(g.j['skins'][0]['joints']) if g.j.get('skins') else 0
    mats = g.j.get('materials', [])
    full = all('normalTexture' in m and 'occlusionTexture' in m and 'metallicRoughnessTexture' in m['pbrMetallicRoughness']
               and 'baseColorTexture' in m['pbrMetallicRoughness'] for m in mats)
    sizes = sorted({png_size(g, im)[0] for im in g.j.get('images', [])})
    lines.append('%-13s %7.2f MB  tris %6d  verts %6d  joints %3d  materials %d  full-PBR %s  textures %d %s  weight-sum err %.5f  max influences %d  bounds y %.3f..%.3f' % (
        name, os.path.getsize(path) / 1e6, tris, verts, joints, len(mats), full, len(g.j.get('images', [])), sizes, worst_sum, worst_inf, lo[1], hi[1]))
    if joints:
        if tris > 60000 or joints > 128 or worst_sum > 1e-3 or worst_inf > 4 or len(mats) > 6 or not full:
            fails.append(name + ' budget/weights')
    return g


def anim_report(out, lines, fails, meta):
    g = GLB(os.path.join(out, 'anims.glb'))
    anims = {a['name']: a for a in g.j['animations']}
    missing = [n for n in REQUIRED if n not in anims]
    extra = [n for n in anims if n not in REQUIRED]
    lines.append('animations: %d, missing %s, extra %s' % (len(anims), missing, extra))
    if missing or extra:
        fails.append('clip names')
    pl = GLB(os.path.join(out, 'player.glb'))
    rv = GLB(os.path.join(out, 'rival.glb'))
    names = [g.j['nodes'][i]['name'] for i in pl.j['skins'][0]['joints'] and [g.byname[pl.j['nodes'][j]['name']] for j in pl.j['skins'][0]['joints']]]
    rest_err = 0.0
    for n in names:
        a = pl.world(n, {}, 0, {})
        rest_err = max(rest_err, np.abs(a - g.world(n, {}, 0, {})).max(), np.abs(a - rv.world(n, {}, 0, {})).max())
    lines.append('shared skeleton: %d joints, max rest-matrix difference between files %.6f' % (len(names), rest_err))
    if rest_err > 1e-4:
        fails.append('rest pose differs')
    # grip points in hand-joint space, from the rest pose
    rest = lambda n: pl.world(n, {}, 0, {})
    local = {s: np.linalg.inv(rest('hand_' + s)) @ rest('hand_%s_weapon' % s)[:, 3] for s in 'lr'}
    left_grip = meta['weapon_space']['left_grip']
    lines.append('%-14s %5s %6s  %-13s %-13s %-10s %s' % ('clip', 'dur', 'frames', 'hilt-R max', 'hilt-L max', 'loop err', 'foot slip mean/max m/s'))
    for name in REQUIRED:
        if name not in anims:
            continue
        ch = g.channels(anims[name])
        m = meta['clips'][name]
        dur = max(ts.max() for ts, _ in ch.values())
        if abs(dur - m['duration']) > 1e-3:
            fails.append(name + ' duration %f %f' % (dur, m['duration']))
        n = m['frames']
        dr, dl, tips, feet = [], [], [], {'l': [], 'r': []}
        for f in range(n + 1):
            cache = {}
            t = f / 30
            w = g.world('hand_r_weapon', ch, t, cache)
            for s, lst, off in (('r', dr, (0, 0, 0)), ('l', dl, left_grip)):
                hand = g.world('hand_' + s, ch, t, cache) @ local[s]
                lst.append(np.linalg.norm(hand[:3] - (w @ np.array([*off, 1]))[:3]))
            tips.append((w @ np.array([0, 0.763, -0.022, 1]))[:3])
            for s in 'lr':
                feet[s].append(g.world('toe_' + s, ch, t, cache)[:3, 3].copy())
        loop = ''
        if m['loop']:
            worst = 0.0
            for key, (ts, vs) in ch.items():
                a, b = vs[0], vs[-1]
                if key[1] == 'rotation':
                    b = b if np.dot(a, b) >= 0 else -b
                worst = max(worst, np.abs(a - b).max())
            loop = '%.5f' % worst
            if worst > 2e-3:
                fails.append(name + ' loop')
        slip = ''
        if m.get('ground_speed'):
            v = np.array([m['direction_gltf_xz'][0], 0, m['direction_gltf_xz'][1]]) * m['ground_speed']
            duty = m['stance_fraction']
            errs = []
            for s, off in (('r', 0.0), ('l', 0.5)):
                for f in range(n):
                    p0, p1 = (f / n + off) % 1.0, ((f + 1) / n + off) % 1.0
                    if p0 < duty - 1e-6 and p1 <= duty + 1e-6 and p1 > p0:
                        vel = (feet[s][f + 1] - feet[s][f]) * 30 + v
                        errs.append(math.hypot(vel[0], vel[2]))
            slip = '%.3f / %.3f' % (np.mean(errs), np.max(errs))
            if np.mean(errs) > 0.10:
                fails.append(name + ' foot slip')
        grip_frames = range(n + 1)
        ev = m.get('events', {})
        if name == 'draw':
            grip_frames = range(int(math.ceil(ev['weapon_to_hand'] * 30)), n + 1)
        if name == 'sheathe':
            grip_frames = range(0, int(ev['weapon_to_hip'] * 30))
        r_max = max(dr[f] for f in grip_frames) if name != 'idle_sheathed' else float('nan')
        l_max = max(dl) if name in TWO_HANDED else float('nan')
        fmt = lambda v: '-' if v != v else '%.1f mm' % (v * 1000)
        lines.append('%-14s %5.2f %6d  %-13s %-13s %-10s %s' % (name, m['duration'], n, fmt(r_max), fmt(l_max), loop, slip))
        if r_max > 0.012 or l_max > 0.015:
            fails.append(name + ' hand off hilt')
    # combo chaining: first pose of the next clip against the previous clip at chain_time
    for a, b in (('slash_1', 'slash_2'), ('slash_2', 'slash_3')):
        ca, cb = g.channels(anims[a]), g.channels(anims[b])
        t = meta['clips'][a]['chain_time']
        err = 0.0
        for bone in ('hand_r_weapon', 'hand_r', 'hand_l', 'head', 'foot_l', 'foot_r'):
            err = max(err, np.linalg.norm(g.world(bone, ca, t, {})[:3, 3] - g.world(bone, cb, 0, {})[:3, 3]))
        lines.append('combo %s@%.2fs -> %s@0: max joint offset %.1f mm' % (a, t, b, err * 1000))
    # sheathed attach: scabbard joint +Y must point back and down, edge (+Z) up
    w = g.world('hip_scabbard', g.channels(anims['idle_sheathed']), 0, {})
    lines.append('sheathed blade axis (glTF) %s, edge axis %s' % (np.round(w[:3, 1], 2).tolist(), np.round(w[:3, 2], 2).tolist()))


ONE_HANDED = {'idle_sheathed': 'sword sheathed, left hand rests on the scabbard', 'draw': 'left hand works the scabbard until 0.86 s',
              'sheathe': 'left hand works the scabbard', 'stagger': 'left arm flails for balance', 'death_front': 'left arm splays',
              'death_back': 'left arm splays', 'victory': 'left hand returns to the scabbard after the flick'}


def mesh_checks(out, lines, fails, meta):
    """Per clip, from the skinned GLB meshes: palm-to-hilt distance and lowest point of body, sword and scabbard."""
    g = GLB(os.path.join(out, 'anims.glb'))
    anims = {a['name']: a for a in g.j['animations']}
    chars = {k: skin.Skin(GLB(os.path.join(out, k + '.glb'))) for k in ('player', 'rival')}
    def verts(name):
        m = GLB(os.path.join(out, name + '.glb'))
        v = np.concatenate([m.acc(p['attributes']['POSITION']) for p in m.j['meshes'][0]['primitives']])
        return np.c_[v, np.ones(len(v))]
    katana, saya = verts('katana'), verts('scabbard')
    joints = chars['player'].names
    palms = {(k, s): c.dominated('hand_' + s) for k, c in chars.items() for s in 'lr'}
    lines.append('')
    lines.append('PER CLIP, skinned meshes, every frame, worst of player and rival')
    lines.append('palm = nearest hand-surface vertex to the hilt axis (limit R 30 mm, L 40 mm); low = lowest point above the floor, mm')
    lines.append('%-14s %6s %8s %8s  %9s %9s %9s %9s' % ('clip', 'frames', 'palm R', 'palm L', 'low body', 'low cloth', 'low sword', 'low saya'))
    for name in REQUIRED:
        ch = g.channels(anims[name])
        m = meta['clips'][name]
        ev = m.get('events', {})
        pr, pl, body, cloth, sword, sheath = [], [], [], [], [], []
        for f in range(m['frames'] + 1):
            t = f / 30
            cache = {}
            world = {n: g.world(n, ch, t, cache) for n in joints}
            drawn = name != 'idle_sheathed'
            if 'weapon_to_hand' in ev:
                drawn = t >= ev['weapon_to_hand']
            if 'weapon_to_hip' in ev:
                drawn = t < ev['weapon_to_hip']
            wm = world['hand_r_weapon' if drawn else 'hip_scabbard']
            sword.append((katana @ wm.T)[:, 1].min())
            sheath.append((saya @ world['hip_scabbard'].T)[:, 1].min())
            a, b = wm[:3, 3] + wm[:3, 1] * -0.205, wm[:3, 3] + wm[:3, 1] * 0.050
            for k, c in chars.items():
                v = c.eval(world)
                body.append(v[c.core, 1].min())
                cloth.append(v[~c.core, 1].min())
                if drawn:
                    for s, lst in (('r', pr), ('l', pl)):
                        p = v[palms[k, s]]
                        u = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
                        lst.append(np.linalg.norm(p - (a + u[:, None] * (b - a)), axis=1).min())
        two = name in TWO_HANDED
        r = max(pr) * 1000 if pr else float('nan')
        l = max(pl) * 1000 if pl else float('nan')
        row = (min(body) * 1000, min(cloth) * 1000, min(sword) * 1000, min(sheath) * 1000)
        lines.append('%-14s %6d %8s %8s  %9.0f %9.0f %9.0f %9.0f' % (
            name, m['frames'] + 1, '-' if r != r else '%.1f' % r, ('%.1f' % l) if two else 'one-hand', *row))
        if r > 30:
            fails.append(name + ' right palm off hilt')
        if two and l > 40:
            fails.append(name + ' left palm off hilt')
        if min(row[0], row[2], row[3]) < -10 or row[1] < -30:
            fails.append(name + ' below floor %s' % [round(x) for x in row])
    lines.append('one-handed by design: ' + '; '.join('%s (%s)' % kv for kv in ONE_HANDED.items()))
    lines.append('')


def reimport(out, lines):
    import bpy
    for name in ('player', 'rival', 'anims', 'katana', 'scabbard'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(out, name + '.glb'))
        arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
        meshes = [o for o in bpy.data.objects if o.type == 'MESH' and any(m for m in o.data.materials)]
        lines.append('reimport %-9s bones %3s  mesh triangles %6d  actions %d' % (
            name, len(arms[0].data.bones) if arms else '-', sum(len(o.data.polygons) for o in meshes), len(bpy.data.actions)))


def run(out, prev):
    lines, fails = [], []
    meta = json.load(open(os.path.join(out, 'characters.json')))
    for name in ('player', 'rival', 'katana', 'scabbard'):
        mesh_report(os.path.join(out, name + '.glb'), lines, fails)
    anim_report(out, lines, fails, meta)
    mesh_checks(out, lines, fails, meta)
    reimport(out, lines)
    lines.append('FAILURES: %s' % (fails or 'none'))
    text = '\n'.join(lines)
    print('VALIDATION\n' + text)
    with open(os.path.join(prev, 'validation.txt'), 'w') as f:
        f.write(text + '\n')
