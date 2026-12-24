# rb_asset: evidence (2026-12-23)

## Contract

`load_glb`: `Ok m` gives `specs.ValidModel m` (engine/rb_asset/specs/Valid.antt): mesh indices below the vertex
count, skin data absent or one per vertex, part materials in range, parent < node, node mesh/skin in range, skin
joints are nodes with one matrix each, material images and track nodes in range, images `width*height*4` bytes.

Checked at run time but not proved: joint numbers of a vertex below the skin's joint count; key values = 3 or 4
per key time; key times non-decreasing.

Mutations refused (output in rb_codec.md): dropping the index check in `validate::mesh`, weakening the parent
check, `>=` to `>` for a track's node.

`load_glb` has no `never_panics` mark: its image decoding spawns threads. `rb_inspect` has no `.verdict.axioms`.

## Tests

`//rb_asset:rb_asset_test`: a GLB built in the test (node order, world transforms, made normals and tangents,
STEP keys, material, embedded PNG), refusals (bad index, node cycle, two parents), 4000 mutated files, the JSON
sidecars, a store. The real files are not in the sandbox; `rb_inspect` covers them.

Added later: one small file with a sparse accessor, a node matrix, a cubic spline, a morph target, a camera, a spot
light and extras, and the same file with each byte changed; reference counts and events; the server from memory
(shared handles, failure, reload, a failed reload) and hot reload of a file in /tmp; WAV in blocks; a screenshot
read back; the code of docs/guide/assets.md. `bazel test //rb_asset:all`: PASSED.

`tools/audit.sh engine/rb_codec engine/rb_asset engine/rb_inspect`: ok. `rb_inspect.verdict` is built (with
`--remote_download_outputs=all`) and there is no `.verdict.axioms`.

The new loaders (`load_scene`, the server) state no contract of their own beyond what `load_glb` gives the model.
Cameras, lights, morph targets and weight tracks are checked at run time only.

## Real files, O3, `rb_inspect`

    B=~/rb/ws/asset/bazel-bin/rb_inspect/rb_inspect
    $B FILE.glb..        # one after the other: read ms, load ms
    $B --set assets      # the 8 GLB files, 4 lightmaps and 2 JSON files, on threads

Single files from /mnt/f (machine busy with other builds):

| file | read ms | load ms |
|---|---|---|
| house_static.glb | 146-229 | 198-200 |
| doors.glb | 69-228 | 57-112 |
| props.glb | 21-41 | 20-22 |
| player.glb | 85-130 | 84-135 |
| rival.glb | 80-118 | 97-102 |
| anims.glb | 21-22 | 21-26 |
| katana.glb | 8 | 13-16 |
| scabbard.glb | 5-9 | 14-18 |

Whole set: 0.50 to 0.75 s over 8 runs, /mnt/f and ext4, peak RSS 0.86 GB, 20 CPUs (load average up to 26).
Target was 3 s, so there is no cooked cache.

Against `assets/characters/preview/validation.txt`: triangles, vertices, joints, materials, textures, clip count
(29), height bounds and weight sum agree for player, rival, katana and scabbard. Against `house.json`: 40 doors,
20 props, 107 colliders, 16 lights; every node and fracture node it names is in doors.glb (924) or props.glb (388).
