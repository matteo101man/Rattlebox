"""One command for everything: textures, geometry, export, bake, previews, validation.

  blender --background --factory-startup -t 4 --python build_all.py -- [--samples N] [--fresh-textures]
"""
import os, shutil, subprocess, sys
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
samples = args[args.index("--samples") + 1] if "--samples" in args else "1024"
if "--fresh-textures" in args:
    shutil.rmtree(os.path.join(HERE, "_build", "textures"), ignore_errors=True)

env = dict(os.environ, OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4")


def stage(script, *extra):
    print("=== %s %s" % (script, " ".join(extra)), flush=True)
    cmd = [bpy.app.binary_path, "--background", "--factory-startup", "-t", "4", "--python-exit-code", "1",
           "--python", os.path.join(HERE, script)]
    if extra:
        cmd += ["--", *extra]
    subprocess.run(cmd, check=True, env=env)


stage("build.py")
stage("bake.py", samples)
stage("preview.py")
stage("preview.py", "broken", "02", "03")
stage("validate.py")
