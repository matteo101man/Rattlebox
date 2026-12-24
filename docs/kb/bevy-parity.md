# Bevy parity map for Rattlebox

Source: https://github.com/bevyengine/bevy (a clone in `third_party/bevy`, not in git), commit `7d20007` (2026-12-23), version `0.20.0-dev`. This is an unreleased main branch, not a published release.
All paths below are relative to `third_party/bevy/crates/`.

**Nothing in this document is evidence that anything has been ported.** It is a map of the source. Rattlebox status is not tracked here.

## 0. Read this first

- 67 crate directories. 643,876 lines of `.rs` in total; 495,948 outside tests; 331,097 of those are neither blank nor comment.
- Shaders are **WESL** (`.wesl`), not WGSL. There are 28,465 lines of them. A search for `*.wgsl` under `crates/` finds nothing.
- There is **no `bevy_hierarchy` crate**. Hierarchy is `ChildOf`/`Children` in `bevy_ecs` (`bevy_ecs/src/hierarchy.rs`, `bevy_ecs/src/relationship/`).
- `bevy_scene` is now the BSN authoring system. The classic "serialize a world, spawn it later" scene is `bevy_world_serialization`, and glTF loading depends on the latter.
- Much of the heavy lifting is in **third-party crates that are not counted above** and must be written in Rattle: `glam` (vectors/matrices/quats, under `bevy_math`), `gltf` + `serde_json`, image decoders (`image`, `ktx2`, `basis-universal`, `zstd`), `mikktspace`, `petgraph`, `taffy` (flexbox/grid), `parley` + `swash` (text shaping and rasterizing), `rodio` (audio), `winit`, `gilrs`, `wgpu`. Their sizes were **not measured**.

### Line-count method

- `total`: all lines in `*.rs` under the crate directory, including its proc-macro sub-crate (`macros/`) where it has one.
- `non-test`: excludes `tests/`, `benches/`, `examples/` directories, `test.rs`/`tests.rs`, and everything after the first column-0 `#[cfg(test)]` in a file. This is a heuristic.
- `code`: `non-test` minus blank lines and lines starting with `//`. Block comments are counted as code.
- `wesl`: raw lines of shader source.
- Dependencies: non-dev `bevy_*` entries in `Cargo.toml`, `bevy_` prefix removed, `?` = optional. `*_macros` sub-crates and `derive`/`ptr`/`platform`/`utils` are omitted where they are pure plumbing.
- "Main public items" were sampled from `pub` declarations and module names. They are not an exhaustive API list.

### Parity classes

- **PORT**: the design carries over; rewrite in Rattle.
- **ADAPT**: keep the user-facing behavior, change the design (CPU renderer, no proc macros, no dynamic downcasting assumed).
- **REPLACE**: the crate wraps a platform library; write a different thing with the same role.
- **N/A**: not applicable, with the reason.

## 1. Every crate

### 1.1 Foundations and app model

| crate | total | non-test | code | wesl | class | purpose; main public items | deps |
|---|---|---|---|---|---|---|---|
| bevy_platform | 5737 | 5207 | 2419 | 0 | REPLACE | no_std/std portability. `HashMap`, `HashSet`, `FixedHasher`, `Instant`, `SyncCell`. Rattlebox needs only hash map, clock, sync for Linux | none |
| bevy_ptr | 1664 | 1612 | 619 | 0 | ADAPT | type-erased pointers. `Ptr`, `PtrMut`, `OwningPtr`, `ThinSlicePtr`. Depends on what Rattle's verifier allows for unsafe memory | none |
| bevy_utils | 1206 | 1163 | 709 | 0 | PORT (parts) | `Parallel`, `DebugName`, `BloomFilter`, `BufferedChannel`, `TypeIdMap` helpers | platform |
| bevy_tasks | 3902 | 3281 | 1970 | 0 | ADAPT | thread pools. `TaskPool`, `Scope`, `ComputeTaskPool`, parallel iterators, `task_scope`. Matters for a CPU renderer: tile rasterization runs on this | platform |
| bevy_reflect | 45115 | 32895 | 20237 | 0 | ADAPT | runtime reflection. `Reflect`, `PartialReflect`, `TypeRegistry`, `Struct`/`Enum`/`List`/`Map`, serde bridge. Derive-driven; needs hand-written or generated registration, only for types that scenes/assets/inspector touch | ptr, utils, annotations? |
| bevy_reflect2 | 15909 | 11533 | 7410 | 0 | N/A (for now) | in-progress successor to bevy_reflect; API not settled. No other crate's Cargo.toml lists it among normal deps | ptr, utils |
| bevy_derive | 772 | 419 | 191 | 0 | N/A | proc-macro derives (`Deref`, `AppLabel`, `bevy_main`); no proc macros in Rattle | macro_utils |
| bevy_macro_utils | 870 | 745 | 499 | 0 | N/A | helpers for proc-macro crates | none |
| bevy_encase_derive | 38 | 38 | 34 | 0 | N/A | derive for GPU uniform layout; no GPU | macro_utils |
| bevy_ecs | 133973 | 100059 | 55308 | 0 | PORT + ADAPT | ECS. `World`, `Entity`, `Component`, `Resource`, `Bundle`, `Query`, `With`/`Without`/`Changed`/`Added`, `Commands`, `Schedule`, `SystemSet`, `Observer`, `Event`, `Message`, `ChildOf`/`Children`. Storage is portable; `SystemParam` magic, derives and `TypeId` need another design | ptr, reflect, tasks, utils |
| bevy_app | 6371 | 4799 | 2565 | 0 | PORT | `App`, `Plugin`, `PluginGroup`, main schedules (`First`..`Last`, `FixedUpdate`), `AppExit`, `HierarchyPropagatePlugin` | ecs, reflect?, tasks |
| bevy_time | 3847 | 2609 | 1065 | 0 | PORT | `Time<Real/Virtual/Fixed>`, `Timer`, `Stopwatch`, run conditions, delayed commands | app, ecs |
| bevy_math | 7382 | 5846 | 3092 | 0 | PORT (plus glam) | `Dir3`, `Isometry3d`, `Rot2`, `Ray3d`, `Rect`, sampling, `ops`. Vector/matrix/quat types are re-exported from glam, which must be written | reflect |
| bevy_shape | 11585 | 5815 | 3890 | 0 | PORT | primitive shapes and bounding volumes. `Sphere`, `Cuboid`, `Capsule3d`, `Plane3d`, `Aabb3d`, `BoundingSphere`, ray/AABB casts. Split out of math | math, reflect |
| bevy_curve | 8841 | 7807 | 4609 | 0 | PORT | `Curve` trait, sample cores, cubic splines, easing. Used by animation and glTF | math |
| bevy_color | 9825 | 7942 | 5343 | 0 | PORT | `Color`, `Srgba`, `LinearRgba`, `Hsla`, `Oklaba`, ..., `Mix`, `Luminance` | math, curve, reflect? |
| bevy_transform | 2738 | 2137 | 1294 | 0 | PORT | `Transform`, `GlobalTransform`, `TransformSystems::Propagate`, `TransformHelper` | app?, ecs?, math, tasks |
| bevy_state | 4876 | 3220 | 1688 | 0 | PORT | `States`, `SubStates`, `ComputedStates`, `State`, `NextState`, `OnEnter`/`OnExit`/`OnTransition`, state-scoped entities | app?, ecs, reflect? |
| bevy_diagnostic | 1317 | 1263 | 906 | 0 | PORT | `Diagnostic`, `DiagnosticsStore`, frame-time/entity-count/log plugins. System-info plugin reads OS stats (REPLACE with /proc) | app, ecs, tasks, time |
| bevy_log | 599 | 599 | 324 | 0 | REPLACE | `LogPlugin` over `tracing`; write a small leveled logger | app, ecs |
| bevy_internal | 441 | 441 | 366 | 0 | PORT (trivial) | umbrella: `DefaultPlugins`, `MinimalPlugins`, preludes | almost everything |
| bevy_dylib | 62 | 62 | 11 | 0 | N/A | Rust dynamic-linking build trick | internal |
| bevy_android | 10 | 10 | 5 | 0 | N/A | Android only | none |

### 1.2 Assets and content

| crate | total | non-test | code | wesl | class | purpose; main public items | deps |
|---|---|---|---|---|---|---|---|
| bevy_asset | 25114 | 17214 | 12421 | 0 | ADAPT | `AssetServer`, `Assets<A>`, `Handle<A>`, `AssetId`, `AssetLoader`, `AssetSaver`, processor, `AssetEvent`. Skip wasm/android/http sources, hot reload and processor at first | android, app, ecs, reflect, tasks |
| bevy_image | 10495 | 8068 | 6351 | 0 | ADAPT | `Image`, `ImageSampler`, `ImageLoader`, texture atlases, KTX2/DDS/Basis/HDR/EXR. CPU sampling and mips must be written; skip GPU block formats | app, asset, color, ecs, math |
| bevy_mesh | 11982 | 10147 | 6956 | 0 | PORT + ADAPT | `Mesh`, `VertexAttributeValues`, `Indices`, primitive mesh builders, normals, mikktspace tangents, `SkinnedMesh`, morph targets. GPU vertex layouts become plain arrays | app, asset, ecs, math, mikktspace?, shape, transform |
| bevy_material | 1322 | 1322 | 892 | 0 | ADAPT | `AlphaMode`, material properties, pipeline descriptors, bind group layouts. Keep alpha mode and properties; drop pipelines | asset, ecs, mesh, reflect, shader |
| bevy_gltf | 7295 | 5716 | 4275 | 0 | PORT (plus a parser) | `GltfPlugin`, `Gltf`, `GltfNode`, `GltfMesh`, `GltfPrimitive`, loader settings, coordinate conversion, animation and skin import. The glTF/GLB/JSON parsing is in the external `gltf` crate | animation?, asset, camera, curve, image, light, material, mesh, transform, world_serialization |
| bevy_animation | 5983 | 4935 | 2990 | 0 | PORT | `AnimationPlayer`, `AnimationClip`, `BlendGraph`, `AnimationTransitions`, `AnimationCurve`, events, morph weights | app, asset, color, curve, ecs, math, mesh?, time, transform |
| bevy_scene | 9389 | 6082 | 3732 | 0 | ADAPT | BSN composable scenes. `Scene`, `SceneList`, `ScenePatch`, `ResolvedScene`. Relies on `bsn!` proc macro; replace with builder functions | app, asset, ecs, reflect |
| bevy_bsn | 1411 | 1251 | 964 | 0 | PORT (late) | parser for the `.bsn` text format. `Bsn`, `BsnEntry`, `BsnValue`, lexer | none |
| bevy_world_serialization | 4553 | 2668 | 1804 | 0 | ADAPT | `DynamicWorld`, `WorldAsset`, `WorldAssetRoot`, `WorldInstanceSpawner`, RON (de)serialization. Reflection-based | app, asset, camera, ecs, reflect, transform |
| bevy_settings | 1488 | 968 | 625 | 0 | ADAPT (late) | `SettingsPlugin`, `SettingsGroup`, save commands; TOML on disk | app, ecs, reflect, tasks, time |

### 1.3 Windowing, input, audio

| crate | total | non-test | code | wesl | class | purpose; main public items | deps |
|---|---|---|---|---|---|---|---|
| bevy_window | 3854 | 3791 | 2064 | 0 | PORT | backend-neutral `Window`, `PrimaryWindow`, `WindowEvent`, `CursorOptions`, `Monitor`. `raw_handle.rs` is REPLACE | app, asset?, ecs, image?, input, math |
| bevy_winit | 4919 | 4268 | 3482 | 0 | REPLACE | winit event loop. Rattlebox needs its own X11 and/or Wayland client, plus framebuffer presentation | window, input, a11y, ... |
| bevy_input | 7224 | 5259 | 2887 | 0 | PORT | `ButtonInput<KeyCode/MouseButton>`, `Axis`, `AccumulatedMouseMotion`, `Gamepad`, touch, gestures | app, ecs, math |
| bevy_input_focus | 3444 | 2024 | 1178 | 0 | PORT (late) | `InputFocus`, focused-input dispatch, tab and directional navigation | app, camera, ecs, input, picking?, window |
| bevy_gilrs | 506 | 445 | 374 | 0 | REPLACE | gamepads via gilrs; write Linux evdev reader | app, ecs, input, time |
| bevy_clipboard | 427 | 427 | 278 | 0 | REPLACE (late) | `Clipboard` over arboard; X11/Wayland selections | app, asset?, ecs, image? |
| bevy_audio | 1930 | 1584 | 919 | 0 | REPLACE | `AudioPlayer`, `AudioSource`, `AudioSink`, `SpatialAudioSink`, `Volume`, `Pitch`. Mixer and decoders are in rodio; write mixer + WAV/OGG decode + ALSA/PipeWire output | app, asset, ecs, math, transform |
| bevy_a11y | 294 | 294 | 108 | 0 | N/A (late) | AccessKit bridge; needs platform accessibility stack | app, ecs |

### 1.4 Rendering

| crate | total | non-test | code | wesl | class | purpose; main public items | deps |
|---|---|---|---|---|---|---|---|
| bevy_camera | 5217 | 4021 | 2222 | 0 | PORT | `Camera`, `Camera3d`, `Projection`, `Exposure`, `Visibility`, `Frustum`, `Aabb`, visibility ranges, render layers | app, asset, ecs, image, math, mesh, shape, transform, window |
| bevy_camera_controller | 3688 | 3688 | 2524 | 0 | ADAPT (optional) | free, pan, pan-orbit controllers. A third-person follow camera is **not** here; write it | camera, input, time, transform, ... |
| bevy_light | 5751 | 5156 | 3183 | 0 | PORT | `DirectionalLight`, `PointLight`, `SpotLight`, `RectLight`, ambient, probes, `CascadeShadowConfig`, `Cascades`, cluster assignment | app, asset, camera, ecs, math, mesh, shape, transform, gizmos? |
| bevy_render | 40112 | 36349 | 25109 | 1467 | REPLACE | wgpu renderer core: extract, render world, phases, pipelines cache, GPU preprocessing, occlusion culling. Write a rasterizer instead. Keep: phase sorting, `ColorGrading`, `Tonemapping` enum, view uniforms | wgpu + most of the above |
| bevy_extract | 2096 | 1581 | 1040 | 0 | ADAPT (optional) | copy components from main world to sub-world. `ExtractComponent`, `ExtractSchedule`, `SyncWorldPlugin`. A CPU renderer can read the main world directly until pipelining is wanted | app, camera, ecs, time |
| bevy_shader | 1185 | 972 | 777 | 0 | N/A | shader assets, WESL imports, shader defs; no shaders on CPU | asset, ecs |
| bevy_core_pipeline | 8423 | 8399 | 6743 | 2071 | ADAPT | `Core3d`/`Core2d` schedules, opaque/transparent passes, prepass, deferred, OIT, skybox, mip generation, tonemapping | render, camera, ... |
| bevy_pbr | 41658 | 41314 | 31925 | 15624 | ADAPT | `StandardMaterial`, `Material`, lighting and shadows, SSAO, SSR, fog, atmosphere, meshlets, decals. Port the math from WESL; drop the pipeline plumbing | core_pipeline, light, material, render, ... |
| bevy_post_process | 4471 | 4379 | 3142 | 1125 | ADAPT | bloom, auto exposure, DoF, motion blur, chromatic aberration, vignette | core_pipeline, render, ... |
| bevy_anti_alias | 2939 | 2939 | 2349 | 1658 | ADAPT (FXAA only); DLSS N/A | `Fxaa`, `Smaa`, `Taa`, CAS, DLSS (NVIDIA GPU only) | core_pipeline, render, ... |
| bevy_solari | 6234 | 6017 | 4928 | 3449 | N/A | hardware ray-traced lighting; needs GPU RT | pbr, render, wgpu |
| bevy_sprite | 2418 | 1400 | 989 | 0 | PORT (late) | `Sprite`, `Text2d`, anchors, 9-slice | app, asset, camera, image, mesh, text? |
| bevy_sprite_render | 7304 | 6858 | 5482 | 960 | ADAPT (late) | 2D batching, `Material2d`, tilemap chunks | render, sprite, ... |

### 1.5 UI, text, tools

| crate | total | non-test | code | wesl | class | purpose; main public items | deps |
|---|---|---|---|---|---|---|---|
| bevy_text | 7817 | 6115 | 4142 | 0 | ADAPT | `TextFont`, `TextLayout`, `TextSpan`, `Font`, `FontAtlasSet`, text editing. Shaping in parley, rasterizing in swash. Start with TTF glyph raster + simple LTR layout | app, asset, color, ecs, image, clipboard |
| bevy_ui | 23461 | 12235 | 8558 | 0 | PORT (plus a layout engine) | `Node`, `Val`, `ComputedNode`, `UiTransform`, `ZIndex`, `Interaction`, gradients, scrolling. Flexbox/grid solving is in external `taffy` | camera, ecs, input, sprite, text, a11y, picking?, ... |
| bevy_ui_render | 8221 | 8132 | 6840 | 1194 | ADAPT | draws rects, borders, rounded corners, shadows, gradients, text, texture slices | render, ui, text, ... |
| bevy_ui_widgets | 21560 | 11253 | 8847 | 0 | PORT (late) | headless `Button`, `Checkbox`, `Slider`, menus, dialogs, docking, text input | ui, input_focus, picking, ... |
| bevy_feathers | 18211 | 15126 | 12463 | 143 | N/A (later) | themed editor widgets; only needed for an editor | ui_widgets, scene, ... |
| bevy_inspector | 26942 | 13371 | 11382 | 0 | N/A (later) | in-app entity inspector; needs reflection + feathers + remote | dev_tools, feathers, remote, ... |
| bevy_fuzzy | 670 | 402 | 305 | 0 | PORT (later) | `FuzzyPattern`, `FuzzyMatch` for pickers | none |
| bevy_annotations | 169 | 169 | 67 | 0 | N/A (later) | reflect attributes (`ValueRange`, `Tooltip`, ...) for inspectors | none |
| bevy_dev_tools | 10042 | 7653 | 5801 | 324 | ADAPT (pick parts) | FPS overlay, frame graph, screenshots, CI testing hooks, infinite grid, inspection data | many |
| bevy_gizmos | 8849 | 8795 | 6229 | 0 | PORT | `Gizmos`, `GizmoConfigStore`, lines, arcs, primitives, retained gizmos, stroke font, transform gizmo | app, asset, camera, color, curve, ecs, math, transform |
| bevy_gizmos_render | 2043 | 2043 | 1790 | 450 | ADAPT | line drawing pipelines; becomes a CPU line rasterizer | gizmos, render, ... |
| bevy_picking | 5198 | 4295 | 2666 | 0 | PORT | pointers, hover map, `Pointer<E>` events, backends, mesh ray casting (`MeshRayCast`) | app, camera, ecs, input, math, mesh?, window |
| bevy_remote | 10487 | 7321 | 4740 | 0 | N/A (later) | JSON-RPC remote inspection over HTTP; needs reflection, JSON, HTTP | dev_tools, ... |

## 2. Port plan (dependency ordered)

Sizes are Bevy's `code` column for the crates named, as a rough scale only. A Rattle port may be far smaller (features dropped) or larger (external crates rewritten). They are not effort estimates.

### Tier 0: language-level prerequisites (no Bevy crate)

1. Confirm what Rattle offers for: generics with trait bounds, type-erased storage (raw bytes + drop function), function pointers or closures stored in containers, a stable per-type id, threads and atomics. The ECS design in section 3 depends on each. **Not verified here.**
2. Without proc macros: component/asset registration is an explicit call; systems take an explicit parameter list or a `fn(&mut World)` plus declared access.
3. Containers (vector, hash map, bitset), file IO, monotonic clock, thread pool.
4. glam replacement: `Vec2/3/3A/4`, `Mat3/4`, `Quat`, `Affine3A`, SIMD where the verifier allows.

### Tier 1: minimum for a third-person sword-fighting game

| step | crates | code lines | needs | first useful proof |
|---|---|---|---|---|
| 1a core | ecs (subset), app, tasks | ~60k | tier 0 | spawn, query, commands, ordered schedule |
| 1b base data | math, shape, curve, color, time, transform + hierarchy, state | ~21k | 1a | fixed-step transforms propagate; states switch |
| 1c platform | window, input, X11/Wayland backend (replaces winit), diagnostic, log | ~6k + new backend | 1a, 1b | window shows a CPU framebuffer, keys read |
| 1d content | asset, image, mesh, material, gltf, world_serialization (spawn path only), scene (builders only) | ~36k | 1b | load a skinned GLB with textures |
| 1e renderer | camera, light, rasterizer (replaces render), pbr subset, core_pipeline subset, tonemap, bloom, FXAA | pbr+core+render 64k in Bevy; rewrite | 1c, 1d | lit, shadowed, textured mesh at target frame rate |
| 1f gameplay | animation, picking (ray casts), gizmos, audio, text, ui, ui_render subset, third-person camera (new) | ~32k + taffy/parley/rodio replacements | 1d, 1e | blend idle/run/attack, hit tests, HUD, sound |

Order inside 1e matters: clip + rasterize + depth, then textures, then skinning, then directional light + BRDF, then cascades, then tonemap, then bloom. **Performance of a CPU PBR renderer is the largest unknown in the whole plan.** Measure it at 1e before building on it.

Physics and collision are **not in Bevy at all**. A sword-fighting game needs character movement and weapon hit detection that must be designed separately.

### Tier 2: quality and authoring

bevy_reflect subset, world serialization save/load, BSN parser and full scene, ui_widgets, input_focus, settings, gamepad (gilrs role), sprite + sprite_render (HUD/particles), dev_tools overlays, extract (if rendering is pipelined on a second thread).

### Tier 3: tooling

remote, inspector, feathers, fuzzy, annotations, clipboard, a11y, asset processor and hot reload, SMAA/TAA, SSAO, fog, decals.

### Not planned

derive, macro_utils, encase_derive, shader, solari, dylib, android, reflect2, DLSS, meshlets, atmosphere (unless wanted), wasm paths.

## 3. Tier 1 algorithm notes

Read from source at the commit above. Where a note says "not re-read", it was not checked in this pass and must be verified before porting.

### 3.1 Entities, archetypes, tables

Files: `bevy_ecs/src/entity/mod.rs`, `archetype.rs`, `storage/table/{mod,column}.rs`, `storage/sparse_set.rs`, `bundle/`, `component/`.

- `Entity` = `{index, generation}`, 64 bits. A stale handle fails the generation check. Allocation and free list: `entity/remote_allocator.rs` (not re-read).
- Each component type has a storage kind: **Table** (default, dense SoA) or **SparseSet** (cheap add/remove).
- An **archetype** is the unique pair (sorted table components, sorted sparse components). `Archetypes::get_id_or_insert` hashes that pair. It points to one **table**; several archetypes share a table if they differ only in sparse components.
- A **table** is `entities: Vec<Entity>` plus one `Column` per component: data, `added` tick, `changed` tick (and optional caller location), all parallel arrays.
- Removing a row is **swap-remove**: the last row moves into the hole; `swap_remove_unchecked` returns the moved entity so its location (archetype row, table row) can be fixed up.
- Insert/remove of components moves the entity between archetypes. Results are cached as graph **edges** keyed by bundle id (`Edges`).
- Archetypes and tables are **never destroyed**. This lets queries cache matches and scan only new archetypes.
- Required components (`component/required.rs`): inserting A also constructs its required B if absent.

### 3.2 Change ticks

Files: `bevy_ecs/src/change_detection/{mod,tick,params,traits}.rs`.

- World has a `u32` change tick. Each system remembers `last_run`; the current run is `this_run`.
- Test (wrapping arithmetic): `since_insert = this_run - tick`; `since_system = min(this_run - last_run, MAX_CHANGE_AGE)`; changed iff `since_system > since_insert`.
- `CHECK_TICK_THRESHOLD = 518_400_000`; `MAX_CHANGE_AGE = u32::MAX - (2*THRESHOLD - 1)`. Periodically every stored tick older than `MAX_CHANGE_AGE` is clamped, so wraparound cannot make old data look new.
- `Mut<T>`/`ResMut<T>` mark changed on **mutable deref**, not on actual value change. `set_if_neq` avoids false positives. `bypass_change_detection` writes silently.
- New in this version: a `SummaryTick` / `AtomicSummaryTick` per storage gives a conservative "may anything here have changed" early-out. Optional for a first port.

### 3.3 Queries and filters

Files: `bevy_ecs/src/query/{state,fetch,filter,iter,access}.rs`.

- `QueryState` caches matched storage ids and a bitset. `update_archetypes` calls `new_archetype` only for archetypes created since last time. Match = data matches AND filter matches AND one of `filter_sets` (all `with` present, all `without` absent).
- `is_dense`: if every fetch and filter is table-stored, iterate tables; else iterate archetypes.
- `With`, `Without`, and `Or` of them are **archetypal** (`IS_ARCHETYPAL = true`): no per-row cost.
- `Added`, `Changed`, `Spawned` are not archetypal: `filter_fetch` compares ticks per row with `is_newer_than`.
- `Access` sets (read/write per component) are what decide system conflicts and reject aliasing queries inside one system.
- `RemovedComponents<T>` reports removals as messages.

### 3.4 Commands

Files: `bevy_ecs/src/world/command_queue.rs`, `system/commands/`.

- A byte buffer of packed `(function pointer, command bytes)` records, not boxed objects. The function reads the command unaligned, advances the cursor, applies it or drops it.
- `apply`: flush the world's own queue first, then run records in FIFO order. After **each** command the world is flushed, so commands queued by hooks/observers run **immediately after their cause**, before the next command in the outer queue.
- A panicking command is caught and routed to the error handler; unapplied commands are dropped (with a warning) if the queue is dropped.
- `Commands::spawn` reserves the entity id immediately; components appear at apply time.
- Per-system queues are applied at **sync points** (3.7), not when the system returns.

### 3.5 Hooks, events, observers, messages

Files: `bevy_ecs/src/lifecycle.rs`, `relationship/mod.rs`, `event/{mod,trigger}.rs`, `observer/`, `message/`.

Three distinct mechanisms:

- **Component hooks**: one per type per lifecycle step (`Add`, `Insert`, `Discard`, `Remove`, `Despawn`). `ChildOf`/`Children` consistency is maintained by these.
- **Events + observers** (push, immediate): `trigger` runs observers synchronously. Order in `trigger_entity_internal` / `trigger_internal`: global observers, then observers on the target entity; for component lifecycle triggers, then per-component global and per-component-per-entity observers. Order *within* one map is unspecified (hash map). `EntityEvent` can propagate up a `Traversal` (default the parent chain) until `propagate(false)`.
- **Messages** (pull, buffered): `Messages<M>` holds two buffers `a` (older) and `b` (current) and a monotonically increasing `message_count`. `update()` swaps and clears `b`, so a message survives two updates. Each reader has its own cursor (`last_message_count`) and reads `a` then `b`.
- `message_update_system` runs in `First`; when a fixed schedule exists it waits until a fixed step has run (`signal_message_update_system`), so `FixedUpdate` readers do not miss messages (`message/update.rs`).

### 3.6 App and main loop

Files: `bevy_app/src/{app,plugin,main_schedule}.rs`, `bevy_time/src/{time,virt,fixed}.rs`.

- Startup once: `PreStartup, Startup, PostStartup`. Every frame: `First, PreUpdate, RunFixedMainLoop, Update, SpawnScene, PostUpdate, Last`.
- `FixedMain`: `FixedFirst, FixedPreUpdate, FixedUpdate, FixedPostUpdate, FixedLast`.
- Animation inserts its own `AnimationApply` schedule before `PostUpdate`.
- Fixed step: `overstep += virtual_delta; while overstep >= timestep { overstep -= timestep; run FixedMain }`. During the loop `Time` is the fixed clock; afterwards it is restored to virtual. Default timestep 15625 us (64 Hz). Virtual delta is clamped to 250 ms to avoid a death spiral.
- Plugins have `build`, `ready`, `finish`, `cleanup` (not re-read).

### 3.7 Schedule graph, ordering, sync points

Files: `bevy_ecs/src/schedule/{schedule,config,set,condition,auto_insert_apply_deferred}.rs`, `schedule/graph/`, `schedule/executor/`.

Build (`build_schedule`):
1. Analyze the **hierarchy** DAG (sets contain systems/sets); detect cycles; remove redundant edges.
2. Analyze the **dependency** DAG (`before`/`after`/`chain`); reject cycles, cross-dependencies between hierarchy and dependency, and ordering between overlapping sets.
3. **Flatten**: replace each set node in the dependency graph by edges to/from all its systems.
4. Run build passes; the default one inserts `ApplyDeferred`.
5. Resolve weak edges, remove redundant edges, find **ambiguities** (unordered pairs with conflicting access).
6. Topologically sort; record dependency counts, dependents, and which sets with run conditions cover each system.

Sync point insertion: walk in topological order keeping `(distance, pending_sync)` per node. A node with deferred buffers (`Commands`) makes each outgoing edge cost 1, unless the edge is marked "ignore deferred". Then every edge `u -> v` with `distance(u) != distance(v)` is replaced by `u -> sync[distance(v)] -> v`, one shared sync node per distance level (a user's own `apply_deferred` is reused).

Run (single-threaded, the model to port first): in topo order, evaluate each not-yet-evaluated **set** condition once (false marks all its systems complete), then system conditions; run; mark its buffers unapplied; an `apply_deferred` node flushes all unapplied buffers; flush once more at the end. The multi-threaded executor (`multi_threaded.rs`, 1124 lines) additionally starts any system whose dependencies are done and whose access does not conflict with running ones; defer it.

### 3.8 State transitions

Files: `bevy_state/src/state/{transitions,freely_mutable_state,computed_states,sub_states,state_set,resources}.rs`, `state_scoped.rs`, `app.rs`.

- `StateTransition` schedule with chained sets: `DependentTransitions, ExitSchedules, TransitionSchedules, EnterSchedules`. It runs once per frame after `PreUpdate` and once at startup (scheduling point in `app.rs`, not re-read).
- `NextState` is `Unchanged | Pending(s) | PendingIfDifferent(s)`. `Pending` (from `set`) allows a **same-state transition**, firing `OnExit`/`OnEnter` again; `PendingIfDifferent` does not.
- Apply: swap the value in `State<S>`, store `PreviousState`, write `StateTransitionEvent {exited, entered}`. Each of the three schedule sets then reads the **last** such message.
- Computed and sub states depend on source states and are ordered by `DEPENDENCY_DEPTH = source depth + 1`, so parents apply before children. A sub state exists only while its source matches.
- `DespawnOnExit` / `DespawnOnEnter` despawn scoped entities on transition.

### 3.9 Transform propagation

Files: `bevy_transform/src/{systems,plugins,bitset_storage}.rs`, `components/`.

- `PostUpdate` (and `PostStartup`): `propagate_transforms` then `sync_simple_transforms`, in `TransformSystems::Propagate`.
- Rule: `global(child) = global(parent).mul_transform(local(child))`; roots: `global = local`.
- Entities with neither parent nor children: recompute only if `Changed<Transform>` / newly added / just orphaned.
- Static-subtree optimization: **mark dirty** by walking ancestors from every changed entity (`Changed<Transform>`, `Changed<ChildOf>`, `Added<GlobalTransform>`, orphaned) into per-table bitsets, stopping at an already-marked ancestor. Changed entities with no marked ancestor are the propagation sources. Then walk down from sources; skip a child if its parent did not change and it is not marked.
- Work is split with `task_scope` over subtrees. The code asserts parent/child consistency to reject malformed graphs.
- A serial top-down walk with change checks is a correct first version.

### 3.10 Assets and glTF

Files: `bevy_asset/src/{handle,assets,event,loader}.rs`, `server/`; `bevy_gltf/src/loader/`.

- `Handle<A>` is `Strong(Arc<StrongHandle>)` or `Uuid`. Dropping the last strong handle reports the drop; `track_assets` frees the value. Without Rust-style `Arc`/`Drop`, this needs explicit refcounting.
- `AssetEvent`: `Added, Modified, Removed, Unused` and a loaded-with-dependencies event (that variant not re-read). Loading is async on the IO task pool; a loader declares extensions and can register labeled sub-assets and dependencies.
- glTF output: meshes, materials, textures, skins, animation clips and graphs, plus a spawnable world per scene. Extension support seen in this crate includes `KHR_lights_punctual`, `KHR_materials_*` (transmission, ior, specular, volume, unlit, emissive_strength, clearcoat, anisotropy, dispersion), `KHR_texture_transform`, meshopt compression.
- Coordinate conversion options are in `convert_coordinates.rs` (not re-read).

### 3.11 Animation

Files: `bevy_animation/src/{lib,graph,animation_curves,blendable,transition,gltf_curves,morph}.rs`.

- Bones carry `AnimationTargetId` (UUID from the name path) and `AnimatedBy(player_entity)`. Curves are stored per target in the clip.
- Graph: DAG with `Blend`, `Add`, `Clip` nodes; each has a weight and a 64-bit **mask**. Mask bits are OR-ed down the tree; a set bit **disables** that mask group.
- "Threaded" graph: a cached postorder, siblings visited in descending index order, because evaluation is stack-based. Rebuilt when graph or clips change.
- Per bone, per frame: walk the postorder. Clip node: sample each curve at `seek_time` and push `(value, weight, node)` (weight is the active animation's times the node's; skip if 0). Blend/Add node: pop each child into a blend register, then push the result with the node weight. Finally `commit_all` writes to the component.
- Blend register, normal: `w_acc += w; value = interpolate(value, new, w / w_acc)` (running weighted average). Additive: `value = value + w * new`. `interpolate` for quaternions is a slerp-like blend in `blendable.rs` (not re-read for quats).
- Cross-fade (`AnimationTransitions`): each outgoing clip's weight declines by `1/duration` per second. Newest outgoing first: `weight = current * remaining; remaining -= weight`; the main clip gets `remaining`. Total stays 1. Expired clips are stopped (blend/add nodes are zeroed instead).
- Animation events fire from the time window crossed this frame: use these for sword hit windows.
- Skinning (`bevy_pbr/src/render/skinning.wesl`): `M = sum(i=0..3) weight[i] * joint_matrix[index[i]]`. `MAX_JOINTS = 256` in the uniform path. On CPU, skin positions, normals and tangents once per frame and reuse for shadow passes.

### 3.12 Camera, visibility, lights

Files: `bevy_camera/src/{camera,projection}.rs`, `visibility/`; `bevy_light/src/`; `bevy_pbr/src/render/light.rs`.

- Perspective is **infinite reverse-Z** (`perspective_infinite_reverse`): near maps to 1, far to 0, depth test is "greater". Right-handed, +Y up, camera looks down -Z.
- Visibility: `Visibility {Inherited, Hidden, Visible}` propagates to `InheritedVisibility`; frustum vs `Aabb` culling sets `ViewVisibility`.
- `Exposure { ev100 }` -> `exp2(-ev100) / 1.2`.
- Point and spot lights are given in lumens and converted to `intensity / (4*pi)`; directional lights are illuminance in lux. Default directional illuminance is `AMBIENT_DAYLIGHT`; shadows default **off**.
- Clustered forward: default `FixedZ { total: 4096, z_slices: 24, first_slice_depth: 5.0 }` (`light/src/cluster/`). On CPU, per-screen-tile light lists are a simpler equivalent.

### 3.13 PBR BRDF as written in the shaders

Files: `bevy_pbr/src/render/{pbr_lighting,pbr_functions,pbr_fragment,pbr_ambient}.wesl`.

Inputs:
- `a = clamp(perceptual_roughness, 0.089, 1)^2`
- `NdotV = clamp(dot(N,V), 0.0001, 1)`
- `F0 = mix(0.16 * reflectance^2, base_color, metallic)`
- `diffuse_color = base_color * (1-metallic) * (1-specular_transmission) * (1-diffuse_transmission)`

Specular (Cook-Torrance GGX):
- `D`: `k = a / (1 - NdotH^2 + (NdotH*a)^2)`, `D = k^2 / pi`
- `V` (height-correlated Smith): `0.5 / (NdotL*sqrt((NdotV - a^2 NdotV)*NdotV + a^2) + NdotV*sqrt((NdotL - a^2 NdotL)*NdotL + a^2))`
- `F`: `F0 + (f90 - F0)*(1-LdotH)^5`, `f90 = saturate(dot(F0, vec3(50*0.33)))`
- multiscatter: `Fr = D*V*F*intensity * (1 + F0*(1/(Fab.x + Fab.y) - 1))`

`Fab`: from a DFG LUT if enabled, else the analytic fit
`r = rough_p*(-1,-0.0275,-0.572,0.022) + (1,0.0425,1.04,-0.04); a004 = min(r.x^2, 2^(-9.28 NdotV))*r.x + r.y; Fab = max((-1.04,1.04)*a004 + r.zw, 0.00005)`.

Diffuse (Disney/Burley, uses the **clamped squared** roughness `a` here):
`f90 = 0.5 + 2*a*LdotH^2; Fd = Schlick(1,f90,NdotL) * Schlick(1,f90,NdotV) / pi`

Directional light: `(diffuse_color*Fd + Fr) * NdotL * light_color_times_lux * shadow`.

Point light:
- range falloff `saturate(1 - (d^2/r^2)^2)^2`, attenuation `= falloff / max(d^2, 1e-4)`
- sphere-light specular: representative point on the sphere toward the reflection vector `R`; `a' = saturate(a + radius/(2d))`; `spec_intensity = (a/a')^2`; D roughness `mix(a, a', specular_fix_remap(a))`; when radius > 0, specular is further scaled by `saturate(NdotL / max(NdotL + radius^2/d^2, 1e-4))`
- diffuse uses the unmodified `L`

Spot light: point light times `saturate(cd*scale + offset)^2`, `cd = dot(-spot_dir, L)`.

Ambient: `(EnvBRDFApprox(diffuse, Fab(1.0, NdotV)) + EnvBRDFApprox(F0, Fab(rough, NdotV)) * saturate(dot(F0, vec3(16.5)))) * ambient_color * occlusion`, with `EnvBRDFApprox(f,Fab) = f*Fab.x + Fab.y`.

Final: `rgb = exposure * (transmitted + direct + indirect) + emissive * mix(1, exposure, emissive.a)`.

Also present and skippable at first: clearcoat (Kelemen visibility), anisotropy, transmission, rect lights (LTC), light textures, atmosphere transmittance, environment maps.

### 3.14 Shadow cascades

Files: `bevy_light/src/cascade.rs`, `directional_light.rs`; `bevy_pbr/src/render/{shadows,shadow_sampling}.wesl`.

- Defaults: 4 cascades, min 0.1, first far bound 10, max 150, overlap 0.2, map size 2048, depth bias 0.02, normal bias 1.8.
- Far bounds: `bound[i] = first * (max/first)^(i/(n-1))`.
- Cascade near: `minimum_distance` for i=0, else `(1-overlap)*previous_far`.
- Fit: transform the 8 frustum-slice corners into light space (rotation only). `diameter = ceil(max(body_diagonal, far_plane_diagonal))`, constant under camera motion. `texel = diameter / map_size`. Center x,y = `floor(center / texel) * texel` (texel snapping stops shimmer); z = `max.z`. Orthographic reverse-Z, depth scale `1/(max.z - min.z)`. Build `clip_from_world` directly; do not invert a matrix.
- Lookup: first cascade with `-view_z < far_bound`; beyond the last means lit.
- Bias: offset the world position by `normal_bias * texel * N + depth_bias * L`; out-of-map samples are lit.
- Blend with the next cascade across `[(1-overlap)*far, far]`.
- Filters: hardware 2x2 compare, Castano 13-tap (9 weighted bilinear compares, divided by 144), Jimenez temporal, optional PCSS. On CPU, start with 2x2 PCF and 1 or 2 cascades at 1024.

### 3.15 Tonemapping

Files: `bevy_core_pipeline/src/tonemapping.wesl`, `tonemapping/{mod,node}.rs`, `tonemapping/luts/`; enum in `bevy_render/src/view/mod.rs`.

Order in `tone_mapping`: clamp >= 0; hue rotate; white balance; exposure / sectional grading; curve; post saturation. Dither: `screen_space_dither`.
- **Default is `TonyMcMapface`**: `uv = c/(c+1) * (47/48) + 0.5/48`, 48^3 LUT (`tony_mc_mapface.ktx2`).
- `Reinhard`: `c/(1+c)`. `ReinhardLuminance`: same on luminance (Rec.709 weights), rescale color.
- `AcesFitted`: input matrix, `(v(v+0.0245786) - 0.000090537) / (v(0.983729v + 0.4329510) + 0.238081)`, output matrix, saturate.
- `AgX`: inset matrix, log2 around 0.18 over [-10, 6.5] EV, 32^3 LUT. `BlenderFilmic`: log2 over [-11, 12], 64^3 LUT.
- `KhronosPbrNeutral`, `SomewhatBoringDisplayTransform`: analytic, no LUT.
- For Rattlebox: AcesFitted or PbrNeutral first (no KTX2 needed), then TonyMcMapface.

### 3.16 Bloom

Files: `bevy_post_process/src/bloom/{mod,settings,downsampling_pipeline,upsampling_pipeline}.rs`, `bloom.wesl`.

- Mip chain height `max_mip_dimension` (default 512), `mip_count = max(ilog2(dim), 2) - 1`.
- First downsample: 13 taps in five overlapping boxes (center 0.5, others 0.125), each weighted by **Karis average** `1/(1 + luma/4)`; clamp to >= 0.0001; optional soft-knee threshold.
- Later downsamples: corners 0.03125, edges 0.0625, center+inner 0.125.
- Upsample: 3x3 tent (4,2,1)/16, blended into the next larger mip with a per-mip constant: `lf = (1 - (1 - m/M)^(1/(1-curv))) * boost`; `hp = 1 - clamp((m/M - f_hp)/f_hp, 0, 1)`; in energy-conserving mode `lf *= 1 - intensity`; `blend = (intensity + lf) * hp`.
- Preset `NATURAL`: intensity 0.15, boost 0.7, curvature 0.95, high-pass 1.0, no threshold, energy conserving.

### 3.17 Passes and ordering of draws

Files: `bevy_core_pipeline/src/{schedule.rs,core_3d/}`, `bevy_material/src/alpha.rs`.

- `Core3d` sets: `Prepass, MainPass, EarlyPostProcess, PostProcess`.
- `AlphaMode`: `Opaque, Mask(cutoff), Blend, Premultiplied, ...` plus `AlphaToCoverage`. Opaque and mask draw with depth write; transparent phase is sorted by view distance (`Transparent3d::sort`), back to front.

### 3.18 UI layout

Files: `bevy_ui/src/{ui_node,val,stack,update}.rs`, `layout/{mod,layout_tree,convert,clipping}.rs`, `widget/`.

- `ui_layout_system` per UI root: sync a layout tree view over ECS nodes; skip if nothing is dirty; otherwise `taffy::compute_root_layout` with available space = target physical size, then `round_layout` (pixel snapping).
- Text and images supply a **measure function** `(known width/height, available space) -> size`.
- `update_computed_nodes` walks top-down, starting with translation `0.5 * target_size`, composing `Affine2` with `UiTransform` and scroll offset, writing `ComputedNode` (size, border, radius) and `UiGlobalTransform`.
- `ui_stack_system` orders draws by `GlobalZIndex`/`ZIndex` and tree order.
- `GhostNode` is skipped by layout; `FixedNode` is laid out against the target.
- For Rattlebox: the solver is the work. Implement flexbox (no grid) first.

### 3.19 Input, picking, gizmos, audio, diagnostics

- Input (`bevy_input/src/button_input.rs`): three sets `pressed, just_pressed, just_released`. `press` adds to `just_pressed` only if newly pressed; `clear` empties the `just_*` sets each frame before new events are applied. `just_*` can be missed or repeated inside `FixedUpdate`; buffer attack input into your own component.
- Picking (`bevy_picking/src/mesh_picking/ray_cast/`): Moller-Trumbore with optional backface culling (`intersections.rs`), AABB pre-test (not re-read). Pipeline: pointer input -> backends emit hits -> hover map -> `Pointer<..>` events.
- Gizmos (`bevy_gizmos/src/gizmos.rs`): per-frame line vertex and color buffers per config group; retained variants exist.
- Audio: Bevy only wraps rodio. Behavior to keep: spawning `AudioPlayer` creates a sink; playback settings choose once/loop/despawn; spatial audio from emitter and listener transforms.
- Diagnostics: named `DiagnosticPath` with a bounded history and smoothed average (`diagnostic.rs`, not re-read).

## 4. What has not been checked

- No Rattle capability was verified against the Rattle compiler.
- Third-party crate sizes were not measured.
- Items marked "not re-read" in section 3.
- Public-item and purpose columns are summaries from module names and declarations, not full API audits. A parity claim for any crate needs its own item-by-item checklist and tests.
