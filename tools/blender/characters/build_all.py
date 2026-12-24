"""Single entry point. blender --background --factory-startup --threads 4 --python build_all.py [-- stage...]"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import bpy
import mesh, preview

OUT = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'assets', 'characters'))
PREV = os.path.join(OUT, 'preview')
TEX = os.path.join(PREV, 'textures')


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def main():
    os.makedirs(TEX, exist_ok=True)
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    if 'look' in args:   # quick geometry check while authoring
        for kind in ('player', 'rival'):
            if kind not in args and ('player' in args or 'rival' in args):
                continue
            clear()
            t = time.time()
            arm, ob, tris = mesh.build_character(kind, TEX)
            print(kind, 'tris', sum(tris.values()), tris, 'time', time.time() - t)
            preview.turnaround(os.path.join(PREV, kind), TEX, kind)
        return
    import export
    export.run(OUT, PREV, args)


main()
