"""Read a GLB and evaluate its skinned mesh per frame (used for floor contact and grip checks)."""
import numpy as np

CLOTH = ('hakama', 'sleeve', 'hair', 'lock', 'obi')


class Skin:
    def __init__(self, glb):
        j = glb.j
        pos, jn, wt = [], [], []
        for mesh in j['meshes']:
            for pr in mesh['primitives']:
                a = pr['attributes']
                pos.append(glb.acc(a['POSITION']))
                jn.append(glb.acc(a['JOINTS_0']).astype(int))
                wt.append(glb.acc(a['WEIGHTS_0']))
        self.pos = np.concatenate(pos)
        self.pos = np.c_[self.pos, np.ones(len(self.pos))]
        self.jn, self.wt = np.concatenate(jn), np.concatenate(wt)
        s = j['skins'][0]
        self.names = [j['nodes'][i]['name'] for i in s['joints']]
        self.ibm = glb.acc(s['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        dom = self.jn[np.arange(len(self.jn)), self.wt.argmax(1)]
        self.dom = dom
        self.core = ~np.array([self.names[i].startswith(CLOTH) for i in dom])

    def dominated(self, joint):
        return np.nonzero(self.dom == self.names.index(joint))[0]

    def eval(self, world, idx=None):
        """world: {joint name: 4x4}. Returns posed positions (n, 3), glTF space (Y up)."""
        m = np.stack([world[n] for n in self.names]) @ self.ibm
        pos, jn, wt = (self.pos, self.jn, self.wt) if idx is None else (self.pos[idx], self.jn[idx], self.wt[idx])
        out = np.zeros((len(pos), 4))
        for k in range(4):
            out += wt[:, k:k + 1] * np.einsum('nij,nj->ni', m[jn[:, k]], pos)
        return out[:, :3]
