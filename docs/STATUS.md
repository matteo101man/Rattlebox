# Status against Bevy

Rattlebox is **not** a complete port of Bevy. No Bevy crate is complete in Rattlebox.
This page compares Rattlebox with the 67 crates of Bevy at commit `7d20007`.
The source of the crate list is `docs/kb/bevy-parity.md`.
This is a snapshot from 2026-12-23. Other authors changed code while this page was written.
The rows for new crates describe a first version of each crate.

## Counts

<!-- counts -->
| What is counted | done | partial | missing | not applicable | total |
|---|---|---|---|---|---|
| Bevy crates | 0 | 52 | 5 | 10 | 67 |
| Listed Bevy features | 94 | 84 | 33 | 0 | 211 |
| Listed features that Bevy does not have | 23 | 6 | 2 | 0 | 31 |
<!-- end counts -->

Run `python tools/parity_count.py` to compute the counts again.

The feature counts come from `docs/parity/*.md`. They count only the features that an author listed.
A crate with no parity table adds no missing features. Thus the feature counts make the coverage look larger than it is.

## Words

| State | Meaning |
|---|---|
| done | Rattlebox has the important behaviour of the crate, and tests use it |
| partial | Rattlebox has a part of the behaviour |
| missing | Rattlebox has no equivalent |
| not applicable | the crate solves a problem that Rattlebox cannot have |

A test name in the last column shows that the source has that test.
The author of this page did not run all tests of all crates for this page.

## Foundations and app model

| Bevy crate | Rattlebox crate | state | what works | what is missing | test or evidence |
|---|---|---|---|---|---|
| bevy_platform | Rattle `std`, rb_platform | not applicable | Linux only; `std` gives maps, sync and time | no portability layer, by design | - |
| bevy_ptr | - | not applicable | the ECS has typed columns | no type-erased pointers | - |
| bevy_utils | rb_utils, Rattle `std` | partial | small map, Bloom filter, text helpers | the other helpers of bevy_utils | `a_small_map_keeps_key_order` |
| bevy_tasks | rb_tasks | partial | scoped chunks, a pool for owned jobs, polled tasks | futures, scopes on the pool, several pools | `a_pool_gives_jobs_back_in_order`; docs/evidence/rb_tasks.md |
| bevy_reflect | rb_reflect | partial | listed fields of structs and enums, get and set by path, closed type registry, text form | type information, attributes, generics, lists, run-time registration | `a_value_round_trips_through_text`; docs/evidence/rb_reflect.md |
| bevy_reflect2 | - | not applicable | nothing | Bevy's successor is not complete upstream | - |
| bevy_derive | - | not applicable | `macro_rules!` does some of the work | procedural derives | - |
| bevy_macro_utils | - | not applicable | nothing | helpers for procedural macros | - |
| bevy_encase_derive | rb_gpu | not applicable | encoders are written by hand | the derive for GPU layouts | `open_round_trips` |
| bevy_ecs | rb_ecs | partial | entities, sparse-set columns, queries, commands, messages, hooks, observers, hierarchy | archetypes, `SystemParam`, automatic parallel systems, runtime components | 17 tests; docs/evidence/rb_ecs.md |
| bevy_app | rb_app | partial | app, plugins, schedules, ordering, sets, fixed step | plugin groups, several sub-apps, some schedules | `stages_run_in_order_and_startup_once`; docs/evidence/rb_app.md |
| bevy_time | rb_app | partial | real, virtual and fixed time, timers, stopwatch | delayed commands, timer run conditions | `timers_and_stopwatch` |
| bevy_math | rb_math | partial | vectors, quaternions, matrices, affine maps | most types of `glam` and of Bevy math | `matrices`, `affine_composes` |
| bevy_shape | rb_bounds, rb_pick, rb_physics | partial | boxes, spheres, capsules, ray tests | planes, frusta, most primitive shapes | `rays_hit_boxes_and_spheres` |
| bevy_curve | rb_curve | partial | many easings, cubic splines, cyclic paths | the `Curve` trait, combinators, NURBS | `segments_meet_their_control_points` |
| bevy_color | rb_color | partial | sRGB and linear, luminance, colour grading | `Color`, HSL, HSV, Oklab and other spaces | `srgb_known_answers` |
| bevy_transform | rb_transform | partial | transforms, propagation, change skip, helper | automatic `GlobalTransform`, parallel propagation | `children_compose_with_parents` |
| bevy_state | rb_app | partial | states, sub states, computed states, transitions | state-scoped entities | `computed_and_sub_states_follow_their_source` |
| bevy_diagnostic | rb_app, rb_dev | partial | a series store, frame counts, FPS data | plugins that fill the store, system information | `the_log_and_the_store_keep_the_latest` |
| bevy_log | rb_app | partial | a bounded log in memory with three levels | output to a terminal or file, filters | `the_log_and_the_store_keep_the_latest` |
| bevy_internal | rb | partial | one umbrella crate and `DefaultPlugins` | plugin groups that you can change; the plugins are not `rb_app::Plugin` | examples/hello; docs/evidence/rb.md |
| bevy_dylib | - | not applicable | nothing | a Rust dynamic-link option | - |
| bevy_android | - | not applicable | nothing | Android is not a target | - |

## Assets and content

| Bevy crate | Rattlebox crate | state | what works | what is missing | test or evidence |
|---|---|---|---|---|---|
| bevy_asset | rb_asset | partial | handles, stores, loads on threads, load state, hot reload, embedded files | processors, meta files, reference counts by drop | `stores`, `references_and_events`; docs/parity/rb_asset.md |
| bevy_image | rb_codec, rb_data | partial | PNG, JPEG and HDR decoders; PNG writer | KTX2, Basis, DDS, samplers, atlases | `png_every_kind_and_filter`, `jpeg_matches_libjpeg` |
| bevy_mesh | rb_mesh, rb_data, rb_asset | partial | primitive builders, skins, normals, tangents | MikkTSpace, many primitives, morphs in the renderer | `round_shapes_are_sound` |
| bevy_material | rb_data, rb_pbr | partial | metallic-roughness data, alpha modes | the material system for custom shaders | `a_masked_material_keeps_its_cutoff` |
| bevy_gltf | rb_asset, rb_codec | partial | GLB meshes, skins, animation, materials, cameras, lights, morph data | `.gltf` files, many extensions, morph targets in the renderer | `the_rest_of_gltf`, `nodes_come_parents_first` |
| bevy_animation | rb_anim | partial | clips, fades, blend spaces, masks, events | a general blend graph, morph playback, step and cubic curves | `a_fade_an_event_and_the_manifest` |
| bevy_scene | rb_scene | partial | entities, parents and reflected components as text, prefabs with patches | the composable scene system, spawning into the ECS, asset handles | `a_scene_round_trips_through_text` |
| bevy_bsn | rb_scene | partial | a text prefab format with inheritance and patches, total parser | the `.bsn` syntax and its macros | `prefabs_and_patches_are_applied` |
| bevy_world_serialization | rb_scene, rb_reflect | partial | text save and load with reflected components | automatic collection of a world, asset handles | `a_document_round_trips_through_text` |
| bevy_settings | rb_settings | partial | a `key = value` file with defaults | plugins, groups, file access, TOML | `a_file_overrides_defaults_and_round_trips` |

## Windows, input and audio

| Bevy crate | Rattlebox crate | state | what works | what is missing | test or evidence |
|---|---|---|---|---|---|
| bevy_window | rb_platform | partial | one window, resize, fullscreen, cursor grab | several windows, monitors, DPI scale | `x11_lengths`; docs/evidence/rb_platform.md |
| bevy_winit | rb_platform | partial | an own X11 client does the role | Wayland, IME, other systems | docs/evidence/rb_platform.md |
| bevy_input | rb_input | partial | keys, mouse, text, action map, record and replay, touch and gamepad state | gestures; no source of touch or gamepad events | `pressed_held_released`, `replay_equals_recording` |
| bevy_input_focus | rb_ui | partial | keyboard focus in order | spatial navigation, a general focus dispatch | `keys_and_mouse_drive_widgets` |
| bevy_gilrs | rb_input | partial | decodes the records of a Linux gamepad, dead zones | nothing opens a device; no rumble | docs/parity/rb_input.md |
| bevy_clipboard | rb_platform | partial | UTF-8 text under 4 KiB over X11 | long transfers, images | docs/parity/rb_platform.md |
| bevy_audio | rb_audio, rb_audio_device | partial | mixer, voices, buses, panned spatial sound, PulseAudio output | Ogg, MP3 and FLAC playback in the mixer, streams, HRTF | `mixer_plays_and_ends_a_voice`; docs/evidence/rb_audio.md |
| bevy_a11y | - | missing | nothing | accessibility | - |

## Rendering

The renderer uses the GPU through `rb_gpu` and the `rb_gpu_host` program.
`docs/PROOFS.md` explains why no theorem covers that program.

| Bevy crate | Rattlebox crate | state | what works | what is missing | test or evidence |
|---|---|---|---|---|---|
| bevy_camera | rb_pbr, rb_render | partial | a perspective camera, frustum culling | camera entities, viewports, render layers, visibility ranges | `culls_what_is_behind` |
| bevy_camera_controller | examples/house_viewer, rb_combat | partial | a free camera in one example, a duel camera | reusable free, pan and orbit controllers | `the_camera_frames_both_and_minds_a_wall` |
| bevy_light | rb_pbr | partial | point, spot and sun lights, cached shadows | clusters, cascades, rect lights, probes | `a_cached_shadow_map_is_redrawn_only_when_its_light_or_the_still_scene_changes` |
| bevy_render | rb_gpu, rb_gpu_host, rb_render | partial | command protocol, validation, draw sort, small graph | compute, extraction, pipeline cache, occlusion culling | `refuses_junk`, `writes_stay_in_their_buffer` |
| bevy_extract | - | not applicable | the game writes draw lists directly | a render world | - |
| bevy_shader | rb_pbr, rb_post | missing | shader text is built into the program | shader assets, imports, definitions | - |
| bevy_core_pipeline | rb_pbr, rb_post | partial | depth prepass, opaque and translucent passes, tonemap | deferred, order-independent transparency, skybox | docs/evidence/rb_post.md |
| bevy_pbr | rb_pbr | partial | metallic-roughness, lightmaps, skinning, simple occlusion and fog | clearcoat, probes, reflections, atmosphere, meshlets | 3 tests; docs/evidence/rb_pbr.md |
| bevy_post_process | rb_post | partial | bloom, vignette | auto exposure, depth of field, motion blur | docs/evidence/rb_post.md |
| bevy_anti_alias | - | missing | rb_pbr uses fixed 4x MSAA, which is not part of this crate | FXAA, SMAA, TAA, CAS | - |
| bevy_solari | - | not applicable | nothing | ray-traced light; the GPU path has no ray tracing | - |
| bevy_sprite | rb_sprite | partial | sprites, atlases, nine-slicing, animation, 2D text, 2D camera | tiled image mode, sprite picking | docs/parity/rb_sprite.md |
| bevy_sprite_render | rb_sprite | partial | sprites in one batch through the UI pass, tile maps | 2D materials and lighting, GPU caching of tile maps | docs/parity/rb_sprite.md |

## UI, text and tools

| Bevy crate | Rattlebox crate | state | what works | what is missing | test or evidence |
|---|---|---|---|---|---|
| bevy_text | rb_text | partial | TrueType glyphs, atlas, lines, an own font | shaping, right-to-left text, wrapping, kerning | `a_tiny_truetype_font_is_read` |
| bevy_ui | rb_ui | partial | row, column and equal-column grid layout, scrolling, focus, buttons | flex wrap, shrink, minimum and maximum sizes | `a_column_is_centred_and_grows`; docs/parity/rb_ui.md |
| bevy_ui_render | rb_post, rb_render, rb_ui | partial | rounded quads, borders, gradients, text, pictures | texture slices, shadows of general nodes | `quads_are_80_bytes_and_a_missing_texture_is_none` |
| bevy_ui_widgets | rb_ui | partial | button, slider, toggle, choice, key binding, one-line text field | menus, dialogs, docking, text selection | `a_toggle_flips_on_enter` |
| bevy_feathers | - | missing | nothing | themed editor widgets | - |
| bevy_inspector | rb_inspector | partial | a data model with entities, fields and a cursor that changes values | a drawn panel and editor widgets | `the_panel_shows_and_changes_values` |
| bevy_fuzzy | rb_fuzzy | partial | scored subsequence search with matched places | the best-score alignment and other options | `the_best_match_comes_first` |
| bevy_annotations | - | missing | nothing | attributes for inspectors | - |
| bevy_dev_tools | rb_dev | partial | data for an FPS overlay and a frame graph, a text dump | drawing of the overlay, test hooks, grid | `the_graph_keeps_the_latest_frames` |
| bevy_gizmos | rb_gizmos | partial | lines, shapes and text labels | gizmo groups, retained gizmos, transform gizmo | `shapes_have_their_lines` |
| bevy_gizmos_render | rb_gizmos | partial | lines are drawn as UI quads | depth test, line joints | `lines_are_cut_at_the_eye_and_land_on_screen` |
| bevy_picking | rb_pick | partial | ray tests and a ray from a pixel | pointer events, hover state, mesh backends | `the_middle_pixel_looks_at_the_target` |
| bevy_remote | rb_remote | partial | list, read and change over a unix socket, a command-line client | HTTP, watching, spawn and despawn, custom methods | `over_a_real_socket`; docs/evidence/rb_remote.md |

## Parts without a Bevy crate

Rattlebox also has rb_physics, rb_combat, rb_destruct, rb_duel, rb_duel_audio, rb_duel_ui, rb_physics2d, rb_noise and rb_codec.
Bevy has no physics and no game code. These parts do not add to the parity with Bevy.
