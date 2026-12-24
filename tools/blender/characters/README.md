# Duel characters

Two original swordsmen, katana, scabbard and 29 combat clips, generated entirely by these scripts
(geometry, textures, rig, keyframes). No downloaded or extracted content.

## Rebuild everything (one command)

Use Blender 4.4. Run the command from the repository root.

    blender --background --factory-startup --threads 4 --python tools/blender/characters/build_all.py

Partial rebuilds: append `-- <stages>` from `player rival weapons anims validate preview`
(`preview clip=slash_1` renders one clip sheet; `look` renders geometry turnarounds only).
Output goes to `assets/characters/` (previews and `validation.txt` in `preview/`).

## Files

| file | what |
|---|---|
| common.py | math, noise, lofted mesh parts |
| skeleton.py | the shared 76-joint rig |
| character.py | both characters' geometry and skin weights |
| paint.py | atlas packing, AO, base colour / normal / ORM painting |
| mesh.py | Blender mesh, materials, armature |
| weapon.py | katana and scabbard |
| anim.py | IK and grip solver, secondary motion, action writer |
| clips.py | the clip poses and timings |
| skin.py | numpy linear blend skinning for floor and hand checks |
| export.py, validate.py, preview.py, sheets.py | export, checks, contact sheets |

## Engine notes

- Clips are only in `anims.glb`. It has the same node names and rest pose as `player.glb` / `rival.glb`.
- Attach `katana.glb` to joint `hand_r_weapon` (drawn) or `hip_scabbard` (sheathed), and
  `scabbard.glb` to `hip_scabbard`, all with identity transforms. Blade along +Y, edge +Z.
- `hand_r_weapon`, `hips` and `hip_scabbard` have animated translation; honour it.
- Switch the katana between joints at the `events` times of `draw` / `sheathe` in `characters.json`.
- All clips are in place; move the capsule in code (`ground_speed`, `move`).
- `chain_time`: start the next combo clip when the current one reaches this time (poses match there).
  A press inside `combo_window` should be buffered until then.
