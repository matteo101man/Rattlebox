# Gameplay crates

Six crates make the duel. They do no IO. The same input gives the same result.

| Crate | Content |
|---|---|
| `rb_math` | Vector, quaternion and matrix math on lanes; never panics |
| `rb_physics` | Capsules, oriented boxes, grid broad phase, casts, swept blade, character controller, box debris, cloth, ragdoll |
| `rb_destruct` | Doors, screens and chests that break |
| `rb_anim` | Clip sampling, blending, layers, state machine, events, root motion, IK, spring bones, joint matrices, clip names |
| `rb_combat` | Fighter state machine, hits, guard, parry, blade lock, posture, lock-on, duel camera, computer opponent |
| `rb_duel` | A match in the house: rounds, breakable doors and props, both skeletons, way-finding, events |

Units are metres and seconds. Y is up. A character faces +Z. Combat runs at a fixed 60 ticks each second.

## The whole match: `rb_duel`

A game needs only this crate and the loaders of `rb_asset`.

```rattle
let data = HouseData::new(&house, &doors_glb, &props_glb);          // house.json, doors.glb, props.glb
let rig_one = Rig::new(&player_glb, &anims_glb, &characters);
let rig_two = Rig::new(&rival_glb, &anims_glb, &characters);
let mut scene = Scene::new(data, Some(rig_one), Some(rig_two), Level::Master, Level::Adept, seed);

// Once for each 1/60 s of real time. `None` lets the computer play that fighter.
scene.update(Some(player_intent), None);
```

What to draw after an update:

- Fighters: `scene.one` and `scene.two` have `position`, `yaw` and `models`. Make the joint matrices with
  `rb_anim::pose::palette(actor.models.as_slice(), skin, &mut out)`. Put the sword at `hand_r_weapon` when
  `scene.duel.one.sword_in_hand()`, else at `hip_scabbard`.
- Doors and props: `scene.items[i]` (same order as `scene.data.items`). Draw a piece while `attached`.
- Loose pieces: `scene.debris.bodies`. `body.kind & 0xffff` is the node index in `doors.glb`, or in
  `props.glb` if `body.kind & rb_duel::house::PROP_PIECE != 0`. The node's name is the piece's name.
- Camera: `scene.camera.position` and `focus`. Add your shake from `scene.shake` (0 to 1).
- Slow motion: `scene.time_scale()` is 0.25 on the last blow. The duel already steps slower; use the value
  for particles and sound.
- `scene.events`: what happened in this update, for sound, sparks, splinters, shake and the HUD. Each has
  `kind`, `who`, `item`, `point` and `direction`. `Tell` marks the computer drawing breath before an attack.
- `scene.phase`, `wins_one`, `wins_two`, `round`; `restart(seed)` starts a new match.

A match is first to 2 rounds. Each round puts the house back together.

The parts below are what `Scene` uses. Use them directly for another kind of scene.

## The game: `examples/samurai_duel`

```
bash rattlebox.sh [--assets DIR] [--characters DIR] [--size 1920x1080] [--seed N]   # in WSL, from the repository
rattlebox.bat                                                                        # on Windows, double-click
```

Controls: W A S D, mouse, left click (cut; held: heavy), middle click (heavy), right click (guard, timed:
parry), Space (step away, also with the sword sheathed), E thrust, F kick, R draw or sheathe, Tab lock, Shift
run, Esc pause, F11 full screen. "Moves" in the title and pause menus lists them. Keys can be changed in
Settings.

- The window opens at 1920x1080 (`--size`). F11 or the setting makes it full screen. The game pauses when the
  window loses the focus.
- Settings are saved in `~/.config/rattlebox/settings.txt` (`RB_SETTINGS`, `--settings FILE`). Quality is Low,
  Medium, High, or Auto (High, with the picture's size following the frame time). There is no vertical sync
  setting: the host presents as soon as a frame is ready.
- Training (title menu): the rival stands, guards, or walks in and cuts slowly (chosen in the pause menu), and
  health and posture refill.
- A round starts face to face in one room, with a short view from the side, and most rounds beside a paper
  door.
- The locked view looks over the shoulder with more room. It keeps to the
  camera boxes of the house, and doors and pieces between it and the fighters are not drawn.

| File in `src` | Does |
|---|---|
| `game.rt` | the ECS world, the systems by stage, the states, loading, drawing |
| `play.rt` | input to `Intent`, the fixed step, messages, entities for fighters and loose pieces, effects, sound |
| `compose.rt` | the renderer's scene, drawn between the last two steps |
| `art.rt` | what is sent to the graphics card once |
| `camera.rt`, `clear.rt`, `fx.rt` | the camera, what is cut away in front of it, particles and trails |
| `sound.rt`, `screens.rt`, `store.rt` | `rb_duel_audio`, `rb_duel_ui`, the settings file |
| `auto.rt` | the computer as player, scripted pictures, timings, state lines |

Test modes: `--bot`, `--shots DIR` (PPM pictures at named moments; `shots.sh` also fails if the window stays
black), `--film DIR` (a short PPM sequence of a match), `--bench SECONDS`, `--dump`, and
`bash engine/examples/samurai_duel/test_input.sh` (synthetic X11 input, checked by the state lines).

## A frame

```rattle
// Once for each 1/60 s.
let first = player_intent;                        // rb_combat::Intent from input
let second = brain.think(duel.two, duel.one);     // or a second player
duel.step(&world, first, second);
camera.update(&world, duel.one.body.position, duel.two.body.position);
for who in 1..=2u32 {
    match duel.sweep(who) {                       // a live blade, for things that are not fighters
        Some((from, to, swing)) => {
            let _ = door.slash(from.base, from.tip, to.base, to.tip, 40, swing, &mut debris, &mut world);
        }
        None => {}
    }
}
debris.step(&world, 1.0 / 60.0);
```

`duel.events` holds what happened in the tick (swing, wound, death, block, parry, guard break, lock,
lock broken, draw), for sound and effects.

To crash a body through a door, call `door.crash(fighter.body.capsule(), velocity, ..)`. `velocity` is the
movement of the fighter in the tick divided by 1/60. It breaks above 2.2 m/s: a run or a dodge, not a walk.

## Combat rules

- `Intent`: `forward` and `side` are relative to the opponent. `attack`, `heavy`, `thrust`, `kick`, `dodge`
  and `draw` are presses (true for one tick). `guard` and `run` are held.
- Attacks chain `slash_1`, `slash_2`, `slash_3`. A press in the combo window, or up to 12 ticks before it,
  is taken.
- Guard blocks from the front after 5 ticks. A new press parries from tick 2 to 13. A press within 24 ticks
  of the last one cannot parry.
- A blocked blow adds posture. At 100 posture the guard breaks and the fighter staggers.
- A kick cannot be blocked. A kick into a guard breaks it.
- A guard press early in `slash_1` or `heavy_slash` cancels the attack (a feint).
- Dodge: no damage from tick 5 to 20.
- Two cuts that fall together, face to face, lock the blades. The fighter with 4 more presses wins. A lock
  ends after 90 ticks.
- A blow freezes the duel for 2 to 5 ticks (hit-stop). Presses made in the freeze are kept.
- Timings come from `assets/characters/characters.json` through `rb_duel::character::table_from`. Without the
  file, `rb_combat::Table::builtin()` holds the same numbers. `house_sim` checks that the two agree.
- Damage and posture are not in the file. They are in `rb_combat/src/moves.rt`.
- A heavy blow or a kick throws the target 3.6 to 4.2 m/s, fast enough to go through a door.
- The computer stands still for 11 to 22 ticks before an attack (`Skill::tell`), so that it can be read.

## Animation

Play the clip that `fighter.clip()` names. Find it with the manifest:

```rattle
let manifest = Manifest::new(model.clips.as_slice(), &[]);   // or renames: &[("slash_1", "at1_a02")]
let index = manifest.clip(duel.one.clip());                  // falls back to a near clip
```

A character set with other names gives the list of renames. Nothing else changes.

- `Animator`: add one state for each clip, call `play(state, fade)`, `advance(dt, ..)`, `evaluate(..)`.
  Use `Motion::Plane` for walk directions. `Layer` puts a clip on some joints (`skeleton.mask("chest")`).
- Order for each character: `evaluate`, `pose::model_space`, `two_bone` (feet, left hand to the joint
  `hand_l_weapon`), `model_space` again, `Spring::update`, `pose::palette`.
- Spring chains of the public rig: `hair1`, `hair2`, `hair3`; `lock1_l`, `lock2_l` (and `_r`);
  `sleeve_a_l`, `sleeve_b_l` (and `_r`); `hakama_f_l`, `hakama_b_l`, `hakama_s_l` (and `_r`); `obi_1`, `obi_2`.
  Add each with `spring.bone(skeleton.find(name), end_offset)`.
- `bind::rebind(clips, nodes, &skeleton)` plays the clips of one file on the skeleton of another.
- Draw the sword at `hand_r_weapon` when `fighter.sword_in_hand()`, else at `hip_scabbard`.

### Blades from the skeleton

Without animation, `rb_combat::blade` moves the blade on fixed arcs. For hits that match the picture, set
`duel.blade_one` and `duel.blade_two` before each step: transform `blade_base` (0, 0.063, 0) and `blade_tip`
(0, 0.763, -0.022) by the `hand_r_weapon` joint into world space.

## Breaking things

`rb_destruct::build` has `shoji`, `screen` and `crate_of`. Call `place(&mut world)` to make one solid.
A swing cuts the pieces its blade passes through, whether or not it also meets the other fighter, and counts
once against the thing's health. A piece with no support falls. When the health reaches 0 every piece but the
frame falls and the box stops being solid; a cut after that brings down the frame. A heavy cut, a kick or a
guard break throws the other back far enough to crash through a shoji close behind. `shoji_paper(&door)` gives an `rb_physics::Cloth`; call its
`slash` with the same blade path, and `advance` it each frame.

## A body that falls

48 ticks into a death clip, `rb_duel` makes an `rb_physics::Ragdoll` of 15 joints with the speed the body
had. It falls on the floor, tables and steps, comes to rest, and `rb_anim::drive` turns the bones after it.
There are no joint angle limits, only distance limits.

## What is proved

| Statement | Where |
|---|---|
| Health never rises from a blow | `rb_combat/src/vitals.rt` `land`, `wound` |
| A swing that has landed cannot damage again | `land` |
| A dead fighter deals no damage, does not act and has no live blade | `land`, `Fighter::step`, `Fighter::striking` |
| A correct frontal guard takes no health damage | `land` |
| One swing counts once on a door; its health never rises | `rb_destruct/src/durability.rt` |
| The debris never holds more pieces than its limit | `rb_physics/src/debris.rt` `spawn` |
| `Animator::play(s)` leaves `s` as the current state | `rb_anim/src/animator.rt` |
| A round counts for its winner only, and no tally falls | `rb_duel/src/scene.rt` `score` |
| `Vec3::from_array` and `to_array` keep the three numbers in order | `rb_math/src/vec.rt` |

The crates are also proved free of panics. These statements are about the functions named. They rely on the
rule that only `vitals` writes health; the compiler does not check that rule, because the field is public.

## Run and measure

```
bash tools/wsl.sh tools/agent_build.sh sim test //rb_math:rb_math_test //rb_physics:rb_physics_test \
    //rb_anim:rb_anim_test //rb_destruct:rb_destruct_test //rb_combat:rb_combat_test //rb_duel:rb_duel_test </dev/null
bash tools/wsl.sh tools/agent_build.sh sim run //examples/duel_sim -- 2000 </dev/null
bash tools/wsl.sh tools/agent_build.sh sim build //examples/house_sim </dev/null
# then, in Linux, from the repository root:  ~/rb/ws/sim/bazel-bin/examples/house_sim/house_sim assets 500
```

`house_sim` is a program and not a Bazel test, because the assets are outside the Bazel workspace.

All figures below are from 2026-12-23 on an i9-10900KF and an RTX 3090 (WSL2), with other builds running.

`house_sim`, the real house and characters, seed 1897, `failures: 0`:

| | master v master | master v novice |
|---|---|---|
| duels (rounds) | 500 | 100 |
| wins | 221 / 279 | 100 / 0 |
| mean fight | 32.6 s (8.4 to 74.0) | 19.1 s (6.3 to 104.1) |
| breaks for a duel, mean | 3.83 | 2.55 |
| duels with 0, 1, 2 to 5, 6 or more breaks | 65, 29, 284, 122 | 27, 10, 56, 7 |
| fighters stuck | 0 | 0 |
| ticks outside the floor slabs (in the garden) | 42182 | 9484 |

Hashes `17054c54a1c78aab` and `6617d0f1e73e823e`. Two light cuts break every door and screen.

Frame rate: after the change to GLX, `--bench 20` at 1920x1080 gave mean 16.7 ms, 99% 19.4 ms (load about 1.9).
That counts frames that reach the X server; Windows shows fewer (see `docs/KNOWN_ISSUES.md`). Figures measured
before that change (15.1 ms, and 9.3 ms on a quiet machine) were not displayed frame rates: the window was black.

## Not done

- Damage, posture, opponent numbers and the camera are first values.
- Left hand and feet IK (`rb_anim::ik`), spring bones and cloth on the shoji are not used.
- Gamepads are not read.
- The asset check samples each clip; it does not check the cross-fades.
- Debris pieces meet each other as world-aligned boxes.
