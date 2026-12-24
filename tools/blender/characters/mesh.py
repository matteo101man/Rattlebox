"""Turn parts into a textured, skinned Blender object under the shared armature."""
import os
import bpy
import numpy as np
from skeleton import *
import paint, character


def make_armature():
    arm = bpy.data.armatures.new('Armature')
    ob = bpy.data.objects.new('Armature', arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for name, parent, head, tail in JOINTS:
        b = arm.edit_bones.new(name)
        b.head, b.tail = head, tail
        if name in ROLL:
            b.align_roll(ROLL[name])
        if parent:
            b.parent = arm.edit_bones[parent]
        b.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob


def make_image(name, arr, folder, data=False):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False, is_data=data)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(folder, name + '.png')
    img.file_format = 'PNG'
    img.save()
    img.pack()
    return img


def occlusion_group():
    g = bpy.data.node_groups.get('glTF Material Output')
    if not g:
        g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        g.nodes.new('NodeGroupInput')
    return g


def make_material(name, base, normal, orm, spec=0.3):
    """glTF-compatible PBR: base colour, tangent-space normal, packed occlusion/roughness/metallic."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']

    def tex(img):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = img
        return t
    tb, tn, to = tex(base), tex(normal), tex(orm)
    nt.links.new(tb.outputs['Color'], bsdf.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(to.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    grp = nt.nodes.new('ShaderNodeGroup')
    grp.node_tree = occlusion_group()
    nt.links.new(sep.outputs['Red'], grp.inputs['Occlusion'])
    bsdf.inputs['Specular IOR Level'].default_value = spec
    nt.nodes.active = tb
    m.use_backface_culling = False
    return m


def mesh_object(name, parts, mats):
    verts, faces, uvs, fmat, weights = [], [], [], [], []
    for part in parts:
        b = len(verts)
        verts += part.verts
        weights += part.weights
        for f, uv in zip(part.faces, part.uvs):
            idx = [i + b for i in f]
            for t in ([(0, 1, 2), (0, 2, 3)] if len(f) == 4 else [(0, 1, 2)]):
                tri = [idx[k] for k in t]
                p = [verts[i] for i in tri]
                if (p[1] - p[0]).cross(p[2] - p[0]).length < 1e-10:
                    continue
                faces.append(tri)
                uvs.append([uv[k] for k in t])
                fmat.append(part.mat)
    used = sorted({i for f in faces for i in f})
    remap = {o: n for n, o in enumerate(used)}
    me = bpy.data.meshes.new(name)
    me.from_pydata([verts[i] for i in used], [], [[remap[i] for i in f] for f in faces])
    for m in mats:
        me.materials.append(m)
    layer = me.uv_layers.new(name='UVMap')
    for poly, uv, mi in zip(me.polygons, uvs, fmat):
        poly.material_index = mi
        poly.use_smooth = True
        for li, c in zip(poly.loop_indices, uv):
            layer.data[li].uv = c
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, [weights[i] for i in used]


def build_character(kind, texdir, arm=None):
    parts = character.build(kind)
    paint.bake_ao(parts)
    spec = character.SPECS[kind]
    mats = []
    for mi in range(4):
        base, nrm, orm = paint.paint_atlas(parts, spec, mi)
        name = '%s_%s' % (kind, paint.ATLAS_NAME[mi])
        mats.append(make_material(name, make_image(name + '_basecolor', base, texdir),
                                  make_image(name + '_normal', nrm, texdir, True), make_image(name + '_orm', orm, texdir, True)))
    character.slim_head(parts)
    arm = arm or make_armature()
    ob, weights = mesh_object(kind, parts, mats)
    groups = {n: ob.vertex_groups.new(name=n) for n in ORDER}
    for i, w in enumerate(weights):
        for bone, v in w.items():
            groups[bone].add([i], v, 'REPLACE')
    ob.parent = arm
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    tris = {p.name: p.tris() for p in parts}
    return arm, ob, tris
