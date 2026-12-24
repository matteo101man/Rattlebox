# Bring your own characters

The duel takes its characters from one folder. `assets/characters` is the one that ships. You can make your own
folder with the same files and run the game on it:

    samurai_duel --socket PATH --characters /path/to/your/characters

Keep files that you may not publish out of git, for example in `assets_private/`, which git ignores.

## The folder

| file | holds |
|---|---|
| `characters.json` | the manifest below |
| `player.glb`, `rival.glb` | a skinned character each |
| `anims.glb` | the skeleton and every animation clip |
| `katana.glb`, `scabbard.glb` | the sword and its sheath, without a skin |

`assets/characters/characters.json` is a complete example. Copy it and change what differs.

## Units and axes

- One unit is one metre. +Y is up. A character faces +Z, so its left side is +X.
- The model's origin is on the ground between the feet.
- Export as GLB (see `assets.md`). Apply scale and rotation to the armature before you export.
- Clips stay in place: the game moves the character. A walking loop moves its feet as if the body went forward at
  `ground_speed` metres a second.
- Clips are matched to a character by node name, so `anims.glb`, `player.glb` and `rival.glb` must use the same
  names. Give only the hips and the two weapon joints moving positions, and only rotations to the rest; then the
  clips also fit a body with other proportions.

## Roles

The game asks for joints by what they do. If a joint of yours has another name, say so in the manifest:

```json
"roles": { "hips": "pelvis", "hand_r_weapon": "sword_socket.R" }
```

A role that the table does not list is a joint of the same name.

| role | joint |
|---|---|
| `hips`, `chest`, `head` | the pelvis, the upper chest, the head |
| `upperarm_l`, `forearm_l`, `hand_l` and `_r` | the arms |
| `thigh_l`, `shin_l`, `foot_l` and `_r` | the legs |
| `hand_r_weapon` | holds the drawn sword; its frame is the weapon space below |
| `hand_l_weapon` | the left hand's grip |
| `hip_scabbard` | holds the sheath, and the sword while it is sheathed |

The first fifteen (all but the last three) make the limp body after a death. If one of them is missing, there is
no limp body. The last three can also be named in `attachments`, which the game reads first.

The `bone` of each hit capsule in `capsules` is a joint's own name, not a role.

## The weapon

Weapon space has its origin in the middle of the right hand's grip, the blade along +Y and the edge toward +Z.
The sword is drawn with the identity on `hand_r_weapon`. `weapon_space` gives the two ends of the part of the
blade that cuts (`blade_base`, `blade_tip`) and where the left hand holds (`left_grip`), all in metres.

## Clips

The names in `anims.glb` and in the manifest's `clips` table are these.

| clips | use | needs |
|---|---|---|
| `idle_sheathed`, `idle_ready` | standing | loop |
| `walk_f`, `walk_b`, `strafe_l`, `strafe_r`, `run_f` | moving | loop, `ground_speed` |
| `draw`, `sheathe` | taking the sword out and away | `events`: `weapon_to_hand`, `weapon_to_hip` |
| `slash_1`, `slash_2`, `slash_3` | the combo | `hit_window`, `combo_window`, `chain_time`, `cancel`, `next` |
| `heavy_slash`, `thrust`, `kick` | other attacks | `hit_window`, `cancel` |
| `guard_start`, `guard_loop`, `guard_hit` | blocking | `block_from`, `cancel`; `guard_loop` loops |
| `parry`, `parried` | parry, and being parried | `parry_window` (`parry`), `cancel` |
| `hit_front`, `hit_back`, `stagger` | being hit | `cancel` |
| `dodge_b`, `dodge_l`, `dodge_r` | dodges | `move`, `invulnerable`, `cancel` |
| `death_front`, `death_back`, `victory` | the end of a round | `hold_last_frame` |

Times in the manifest are seconds from the start of the clip, and a window is `[from, to]`. The game plays by
these numbers, so a hit lands in `hit_window`: make the fastest part of your swing fall there. `duration` must be
the clip's length.

## Check it

    rb_inspect --set FOLDER

`FOLDER` here is one with `characters/` and `house/` inside, like `assets/`. It loads every file and exits with
status 1 if one is refused. It does not check that the roles and clips of this page are all there: start the
game and watch each move.
