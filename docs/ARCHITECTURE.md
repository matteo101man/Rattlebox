# Rattlebox architecture

Status: design. Nothing here is evidence that something works. `docs/STATUS.md` (generated from builds) is.
Background: `docs/kb/` (language, std/OS, Bevy parity, source games).

## 1. Binding rules

1. **Plain Rattle only.** Every engine and game source file is `.rt`. No `.rs`, no `#![dialect(Rust)]`, no C, C++ or
   Rust source of ours. `extern "C"`, `cc_deps` and axioms are allowed in ONE crate, `rb_gl`, and only the
   `rb_gpu_host` program may depend on it. `tools/audit.sh` fails the build otherwise.
2. **Proved by default.** Each crate builds with its proofs. `proved = False` is allowed only as a separate,
   clearly named `*.fast` iteration target, never as a dependency of a release target.
3. **No weakening to pass.** Do not delete a contract, add an axiom or mark a crate unproved to get a green build.
   If a proof cannot be done, write it in `docs/STATUS.md` with the reason.
4. **Claims come from builds.** README numbers and "proved" statements must name the command that shows them.
   Correct wording: "proved free of undefined behaviour, given Rattle's trusted base". Not "bug free".
5. **No private assets.** `assets_private/` never enters git, and neither does a derived file.
6. Bevy is MIT/Apache-2.0. Reimplement from its behaviour; when code is translated closely, say so in `NOTICE`.

## 2. Consequences of the platform

- Linux x86-64 only, so WSL2 + WSLg on Windows. `rattlebox.bat` starts the game.
- The engine must use the GPU. No GPU can be reached without a system library, so the engine runs as two programs,
  both written in Rattle:
  - **the game** (`samurai_duel`): all engine and game logic, the X11 window and input, audio, and the encoding of
    GPU commands. No foreign code, so it can get Rattle's full verdict.
  - **`rb_gpu_host`**: a small executor. It reads commands from a unix socket, validates them, and calls GLX and
    OpenGL 4.6 (Mesa `d3d12` driver, RTX 3090) to draw into the game's window by its X11 window id. Its foreign
    contracts are axioms and no theorem covers its executable. Say this in every claim about proofs.
- Measured with `tools/probe_split_gl.sh` (Python stand-in, clear + present only): 286 fps at 1920x1080. Vulkan in
  this WSL reaches only a CPU device, so it is not used.
- Rattle has no mmap or fd passing, so the socket carries data inline: meshes and textures once, then per frame only
  uniforms, joint matrices, instance data and draw lists. Target below 1 MB per frame.
- A Rattle program cannot start another, so `rattlebox.sh`/`rattlebox.bat` starts both and sets
  `GALLIUM_DRIVER=d3d12`, `MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA`, `LD_LIBRARY_PATH=/usr/lib/wsl/lib`.
- **Present with GLX, never EGL.** Mesa's EGL on X11 presents only through MIT-SHM, which fails under WSLg
  ("Failed to attach to x11 shm"): the window stays black while `glReadPixels` captures look right. Treat that
  message as a failure. `tools/test_visible.sh` reads the window itself; a capture proves nothing about it.
- **The host presents by itself**: off-screen drawing, readback, `PutImage` into a pixmap, one `CopyArea` to the
  window. No frame in the window is torn; `glXSwapBuffers` tore.

## 3. How we keep proofs affordable

- **Floats.** Operators on bare `f32` owe a no-NaN goal. So math types wrap SIMD lanes (`Vec3`/`Vec4`/`Quat` on
  `f32x4`, wide code on `f32x8`), and scalars use `Real = MaybeNan<f32>`. Neither owes float goals.
- **Indexing.** `a[i]` owes a bound. Hot loops get it from an invariant or a mask; elsewhere use `get`.
- **Integers.** Use `wrapping_*`/`saturating_*` where wrapping is meant; otherwise prove the bound.
- Crates stay near 1000 lines. No unsafe outside `rb_lanes`, and there only if a measurement needs it.
- Everything the user of an engine type declares derives `Drop` (or `Copy`).
- Simulation crates do no IO and are deterministic: same inputs, same state hash. Only `rb_platform`, asset
  loading and `main` are `#[unconfined]`.
- Beyond memory safety, some properties are stated and proved (section 6).

## 4. ECS

Bevy finds component types at run time. Rattle cannot generate proofs for `Any` on types with arguments, so
Rattlebox uses a **closed world**: a game lists its components once and a `macro_rules!` macro writes the world.

    world! { pub struct World { components { transform: Transform, .. } resources { time: Time, .. }
                                messages { hit: HitMessage, .. } } }

- `Entity { index: u32, generation: u32 }`; a stale handle fails the generation check.
- One column per component: dense `Vec<T>` + `Vec<Entity>` + sparse index, with `added`/`changed` ticks.
  This is a sparse set, not Bevy's archetype tables. The parity table must say so.
- Queries are macros over disjoint fields, driven by the shortest column, with `with`/`without`/`changed`.
- Commands are an enum queue applied in FIFO order at sync points. Hooks keep `ChildOf`/`Children` consistent.
- Messages are double buffered with reader cursors, as in Bevy. Observers are explicit handler lists.
- Schedules: Startup, First, PreUpdate, Fixed (60 Hz), Update, PostUpdate, Last, Render; states with enter/exit.

## 5. Crates (dependency order)

| Crate | Role | Bevy counterpart |
|---|---|---|
| rb_lanes | SIMD load/store helpers, `Real` | (glam) |
| rb_math | Vec, Mat, Quat, Affine, shapes, curves, ray tests, fast sin/cos | bevy_math, bevy_shape, bevy_curve |
| rb_color | colour spaces, tonemap curves | bevy_color |
| rb_ecs | entities, columns, commands, messages, world macros | bevy_ecs |
| rb_app | schedules, plugins, time, states, diagnostics | bevy_app, time, state, diagnostic |
| rb_tasks | worker pool over disjoint slices | bevy_tasks |
| rb_transform | transforms, hierarchy propagation | bevy_transform |
| rb_codec | inflate, PNG, JSON, WAV, GLB container | (image, gltf crates) |
| rb_asset | handles, stores, loading | bevy_asset, image, mesh, gltf |
| rb_anim | clips, blending, layers, state machine, events | bevy_animation |
| rb_gpu | command types, encoder, decoder with validation, render graph, resource ids | bevy_render |
| rb_gl, rb_gpu_host | GLX/OpenGL 4.6 imports and the executor program (the only foreign calls) | wgpu |
| rb_pbr | GLSL shaders, PBR materials, lights, cascaded and spot shadows, lightmaps, GPU skinning, SSAO, fog | bevy_pbr, light, camera |
| rb_post | tonemap, bloom, FXAA, resolve | bevy_core_pipeline, post_process |
| rb_text, rb_ui | font, layout, widgets, HUD | bevy_text, bevy_ui |
| rb_gizmos, rb_pick | debug lines, ray picking | bevy_gizmos, bevy_picking |
| rb_physics | capsules, boxes, sweeps, rigid debris, cloth | (none; from user's games) |
| rb_combat | guard/parry/lock resolver, swept blade hits, combos, AI | (none; from user's games) |
| rb_input | keys, mouse, action map, replay | bevy_input |
| rb_platform | X11 window, PulseAudio, clock | bevy_window, winit, audio |
| rb_audio | mixer, voices, spatial pan | bevy_audio |
| samurai_duel | menu and demo | example game |

## 6. Properties to prove beyond memory safety (targets, not results)

- rb_ecs: a despawned entity handle never resolves again (until generation wrap); swap-remove keeps the index map exact.
- rb_gpu: decoding never panics on any bytes, and an accepted command names only live resources and in-range data.
- rb_combat: health never rises from a hit; one swing damages a target at most once; a dead fighter never acts;
  a correct guard takes no health damage.
- rb_codec: decoders never panic on any input bytes.

## 7. Demo

Menu -> duel in the 1890s house. 1920x1080, target 60 fps, measured on the RTX 3090.
Indirect light is baked; direct lights are real-time PBR with shadows on house, doors, debris and characters. Doors have an intact and a
fractured state; a swept blade, a kick or a thrown body breaks them, and the pieces become rigid debris.
Character sets are swappable by logical clip names: `assets/characters` (original, public) or `assets_private`.
Headless mode: scripted input, fixed step, PPM/PNG frame dump, state hash. Agents test with it.

## 8. Order of work

1. Pilot: `rb_lanes`, `rb_math` core, `rb_platform` X11. Opens a window, times frames, and gets a proved build.
   Everything else waits for its lessons (`docs/kb/lessons.md`).
2. GPU spike: `rb_gl` + `rb_gpu_host` clear, then a textured house at 1080p sent from the pure game process. Measure.
3. ECS/app/tasks, codec/asset, anim, in parallel. Then pbr/post, physics/combat, ui/audio. Then the game.
4. Audit, benchmarks, pictures, docs in ASD-STE100 style, public repo after a check for private material.
