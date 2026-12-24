# What the proofs say

Rattlebox is proved free of undefined behaviour, given Rattle's trusted base.
This statement does not mean that Rattlebox has no bugs.
This page lists the functional contracts, their limits, and the parts that you must trust.

## Three kinds of statement

| Kind | Who states it | What checks it |
|---|---|---|
| Safety: no undefined behaviour | Rattle, for all safe code | the Rattle checker, on each build |
| No panic: `#![never_panics]` | the first line of a crate | the Rattle checker, on each build |
| Functional contract | `ensures`, `requires` or a ghost invariant in the source | the Rattle checker, on each build |

A test is not a proof. This page does not list tests as proofs.

## Crates without the no-panic statement

These crates can panic: rb, rb_asset, rb_audio_device, rb_duel_audio, rb_duel_ui, rb_gizmos, rb_gl, rb_pbr, rb_platform, rb_post and rb_render.
The other `rb_*` crates have `#![never_panics]`.
In such a crate, a function can still state `panics_only_if`. Then it can panic under the stated condition.
For example, rb_ecs methods that call code of the game state `panics_only_if { ⊤ }`.
`#![never_panics]` does not cover memory exhaustion or a stack overflow.

## How to read the contract list

- `result` is the value that the function returns. A promise about success says nothing about failure.
- "Mutant" means that an author broke the body on purpose, and the build refused it.
- A `-` in the mutant column means that no mutation run is recorded for that row. Such a contract can be weaker than you think.
- The outputs of the mutation runs are in `docs/evidence/CRATE.md`.
- Specifications are in `engine/CRATE/specs/`. Read them, because a contract is only as good as its specification.

The list comes from the source. The words come from `tools/contract_notes.tsv`.

```
bash tools/list_contracts.sh          # write the list again
bash tools/list_contracts.sh --check  # fail if the list is old
```

## Contracts

<!-- contracts -->
Functions and types with a contract: 226. Clauses: 305. Rows with a recorded mutant: 96. Rows with no note: 0.

### examples/blocks

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/examples/blocks/src/levels.rt:34` | `level_of` | `ensures inside` | The level number is below 3. | It does not say which level is used. | returns `n` |
| `engine/examples/blocks/src/play.rt:157` | `lose_life` | `ensures` | The number of lives does not rise. | It does not say that one life is lost. | adds a life |

### examples/samurai_duel

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/examples/samurai_duel/src/num.rt:68` | `lock_share` | `ensures bounded` | The player's share of a blade lock is at most 1000. | It says nothing about who is ahead or how the share follows the presses. | saturating_mul(125).min(1000) replaced by saturating_mul(300) |

### rb

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb/src/engine.rt:307` | `rest_of_frame` | `ensures short`, `ensures fills` | The sleep is 6900 microseconds at most, and it fills a shorter frame. | It says nothing about the real sleep time. | a longer sleep |

### rb_anim

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_anim/src/animator.rt:184` | `play` | `ensures plays_it` | After the call, the current state is the given state. | It says nothing about the fade or the pose. | removed `self.current = state` |

### rb_app

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_app/src/time.rt:93` | `take_fixed_step` | `ensures used` | A step that is taken lowers the stored surplus of time. | It does not say by how much, or how many steps run. | - |
| `engine/rb_app/src/time.rt:113` | `clamp_delta` | `ensures bounded`, `ensures short` | A frame counts for 250 ms at most. A shorter frame is not changed. | It says nothing about virtual time or pause. | removed the upper limit |
| `engine/rb_app/src/timer.rt:23` | `tick` | `ensures within`, `ensures same` | A timer never passes its duration, and the duration does not change. A stopwatch never goes back. | It does not say when a timer reports that it finished. | a one-shot timer runs past its duration |
| `engine/rb_app/src/timer.rt:90` | `tick` | `ensures forward` | A timer never passes its duration, and the duration does not change. A stopwatch never goes back. | It does not say when a timer reports that it finished. | a one-shot timer runs past its duration |

### rb_asset

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_asset/src/model.rt:734` | `load_glb` | `ensures valid` | A model that loads obeys `ValidModel`: all indices and references are in range. | It does not say that the model matches the file. Vertex joint numbers and key counts are checked, not proved. | see the validate rows |
| `engine/rb_asset/src/validate.rt:9` | `below` | `ensures` | `true` means that all indices are below the bound. | `false` promises nothing. | - |
| `engine/rb_asset/src/validate.rt:22` | `fits` | `ensures` | `true` means that the optional index is below the bound. | `false` promises nothing. | - |
| `engine/rb_asset/src/validate.rt:31` | `parts` | `ensures` | `true` means that each part names a material that exists. | It says nothing about the index ranges of parts. | - |
| `engine/rb_asset/src/validate.rt:44` | `mesh` | `ensures` | `true` means that indices and materials are in range, and skin data is complete or absent. | It says nothing about the values of positions or normals. | dropped the index check |
| `engine/rb_asset/src/validate.rt:52` | `meshes` | `ensures` | `true` means that each mesh passes the mesh check. | `false` promises nothing. | - |
| `engine/rb_asset/src/validate.rt:65` | `nodes` | `ensures` | `true` means that parents come first, and mesh and skin references exist. | It says nothing about transforms. | weakened the parent check |
| `engine/rb_asset/src/validate.rt:78` | `skins` | `ensures` | `true` means that joints are nodes and each joint has one matrix. | It says nothing about matrix values. | - |
| `engine/rb_asset/src/validate.rt:92` | `materials` | `ensures` | `true` means that texture references name images that exist. | It says nothing about factors. | - |
| `engine/rb_asset/src/validate.rt:111` | `tracks` | `ensures` | `true` means that each track names a node that exists. | It says nothing about key times or values. | `>=` to `>` in the node check |
| `engine/rb_asset/src/validate.rt:124` | `clips` | `ensures` | `true` means that all tracks of all clips pass the track check. | It says nothing about clip duration. | - |
| `engine/rb_asset/src/validate.rt:137` | `images` | `ensures` | `true` means that each image has width x height x 4 bytes. | It says nothing about pixel values. | - |
| `engine/rb_asset/src/validate.rt:184` | `model` | `ensures` | `true` means that the whole model obeys `ValidModel`. | `false` promises nothing. It does not say which part failed. | - |

### rb_audio

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_audio/src/limit.rt:8` | `safe_bits` | `ensures` | The result is the bits of a number in [-1, 1], for all inputs. | It does not say that the number is near the input. | moved the upper limit one step |
| `engine/rb_audio/src/limit.rt:25` | `push_limited` | `ensures` | If the output was in range before, it stays in range. | It says nothing about the count or order of samples. | - |
| `engine/rb_audio/src/mixer.rt:582` | `render` | `ensures` | If the output was in range before, it stays in range. | It says nothing about the mix, the length or the timing. | - |
| `engine/rb_audio/src/ring.rt:6` | `wrap_index` | `requires`, `ensures` | With a capacity above zero, the result is below the capacity. | It does not say which slot the result is. | - |

### rb_bounds

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_bounds/src/lib.rt:63` | `from_points` | `ensures empty`, `ensures found` | No points give no box. One point or more gives a box. | It does not say that the box contains the points. | returned `None` for points |

### rb_codec

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_codec/src/hdr.rt:149` | `decode` | `ensures sized` | A decoded image has width x height x 3 values. | It does not say that the values are correct. | - |
| `engine/rb_codec/src/jpeg/pixels.rt:174` | `assemble` | `ensures sized` | A result has width x height x 4 bytes. | It does not say that the pixels are correct. | - |
| `engine/rb_codec/src/jpeg.rt:236` | `decode` | `ensures sized` | A result has width x height x 4 bytes. | It does not say that the pixels match the file. | - |
| `engine/rb_codec/src/png.rt:71` | `channels` | `ensures` | The result is 1, 2, 3 or 4. | It does not say that the number is right for the color type. | - |
| `engine/rb_codec/src/png.rt:491` | `decode` | `ensures sized` | A result has width x height x 4 bytes. | It does not say that the pixels match the file. | size computed with 3 bytes |
| `engine/rb_codec/src/png.rt:517` | `decode16` | `ensures sized` | A result has width x height x 4 values. | It does not say that the values match the file. | - |
| `engine/rb_codec/src/vorbis.rt:50` | `decode` | `ensures channels` | A sound has 1 to 8 channels. | It says nothing about the samples or their count. | - |
| `engine/rb_codec/src/wav.rt:103` | `layout` | `ensures channels` | A layout has 1 to 8 channels. | It does not say that the data range is in the file. | - |
| `engine/rb_codec/src/wav.rt:148` | `decode` | `ensures channels` | A sound has 1 to 8 channels. | It says nothing about the samples. | - |
| `engine/rb_codec/src/zlib.rt:13` | `inflate_exact` | `ensures sized`, `ensures decodes` | A result has the requested length and equals the output of the reference decoder. | A failure promises nothing. The reference decoder is part of the statement. | removed the length check |
| `engine/rb_codec/src/zlib.rt:34` | `deflate` | `ensures` | The reference decoder gives the input back from the result. | It says nothing about the size of the result. | - |

### rb_color

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_color/src/lib.rt:104` | `lut` | `ensures` | The table has 32 x 32 x 32 entries of 4 bytes. | It says nothing about the colors. | removed one byte of each entry |

### rb_combat

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_combat/src/fighter.rt:182` | `enter` | `ensures` | A change of action does not change health. | It does not say that the action is permitted. | - |
| `engine/rb_combat/src/fighter.rt:191` | `start` | `ensures` | The start of an attack does not change health. | It says nothing about stamina. | - |
| `engine/rb_combat/src/fighter.rt:200` | `striking` | `ensures dead_never_strikes` | A fighter with no health never strikes. | It does not say when a live fighter strikes. | removed the alive test |
| `engine/rb_combat/src/fighter.rt:261` | `choose` | `ensures` | The choice of an action does not change health. | It says nothing about which action is chosen. | - |
| `engine/rb_combat/src/fighter.rt:292` | `step` | `ensures dead_stays_dead`, `ensures dead_begins_nothing`, `ensures` | A dead fighter does not act or begin. A step does not change health. | It says nothing about movement or posture. | the dead branch acts |
| `engine/rb_combat/src/vitals.rt:57` | `alive` | `ensures` | No health means not alive. | It does not say that health above zero means alive. | - |
| `engine/rb_combat/src/vitals.rt:63` | `recover` | `ensures` | Recovery does not change health. | It says nothing about the recovered amounts. | - |
| `engine/rb_combat/src/vitals.rt:70` | `strain` | `ensures` | Strain does not change health. | It says nothing about when posture breaks. | - |
| `engine/rb_combat/src/vitals.rt:83` | `wound` | `ensures` | A wound never raises health. | It does not say how much health is lost. | - |
| `engine/rb_combat/src/vitals.rt:91` | `land` | `ensures no_gain`, `ensures once`, `ensures stays_done`, `ensures marks`, `ensures dead_deals_nothing`, `ensures guard_holds` | A hit never raises health. One swing harms once. A dead attacker does no harm. A guard stops a frontal blockable blow. | It says nothing about posture damage or the reported outcome in all cases. | removed `swing.done`; removed the dead-attacker test; a guard lets damage through |

### rb_curve

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_curve/src/spline.rt:69` | `locate` | `ensures inside` | With one segment or more, the segment index is in range. | It does not say that the segment is the correct one. | returned `count` past the end |

### rb_destruct

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_destruct/src/durability.rt:16` | `take` | `ensures` x3 | Health never rises. A repeated swing does no damage. | It does not say when an object breaks. | removed the `last_swing` test |
| `engine/rb_destruct/src/durability.rt:32` | `destroy` | `ensures` | Health does not rise. | It does not say that health becomes zero. | - |

### rb_dev

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_dev/src/lib.rt:8` | `bar` | `ensures fits` | A bar is not higher than the graph. | It says nothing about the scale. | bar one above the height |

### rb_duel

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_duel/src/scene.rt:106` | `score` | `ensures one_never_falls`, `ensures two_never_falls`, `ensures first_wins_alone`, `ensures second_wins_alone`, `ensures a_draw_counts_for_neither` | Scores never fall. A round gives no point to the loser. A draw gives no point. | It does not say that the winner gets exactly one point. | point given to the other side |

### rb_duel_audio

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_duel_audio/src/director.rt:85` | `choose` | `ensures within`, `ensures fresh` | The choice is in range, and differs from the last one if possible. | It does not say that the choices are random or even. | - |
| `engine/rb_duel_audio/src/director.rt:104` | `music_level` | `ensures bounded` | The level is 1000 at most. | It says nothing about which level applies to a phase. | - |

### rb_duel_ui

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_duel_ui/src/backdrop.rt:21` | `noise` | `ensures` | The value is 255 at most. | It says nothing about the pattern. | - |
| `engine/rb_duel_ui/src/front.rt:32` | `fade_alpha` | `ensures` | The alpha is 1000 at most. | It does not say that the alpha rises with age. | changed the factor |
| `engine/rb_duel_ui/src/model.rt:41` | `next_screen` | `ensures to_title`, `ensures settings_opens`, `ensures back_returns`, `ensures changes_stay` | Four commands lead to their screens. | It says nothing about the other commands. | `Back` stays on the screen |
| `engine/rb_duel_ui/src/model.rt:147` | `callout_alpha` | `ensures` | The alpha is 1000 at most. | It says nothing about the fade shape. | removed the limit |
| `engine/rb_duel_ui/src/model.rt:160` | `hint_alpha` | `ensures` | The alpha is 1000 at most. | It says nothing about the fade shape. | - |

### rb_ecs

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_ecs/src/commands.rt:36` | `push` | `ensures` | A command goes to the end of the queue. | It does not say that the world applies the commands in that order. A test checks that. | - |
| `engine/rb_ecs/src/entity.rt:49` | `is_alive` | `ensures stale` | A stale handle is never alive. | It does not say that a fresh handle is alive. | - |
| `engine/rb_ecs/src/entity.rt:88` | `alloc` | `ensures monotone` | An allocation keeps all stale handles stale. | It does not say that the new handle differs from all live handles. | - |
| `engine/rb_ecs/src/entity.rt:115` | `free` | `ensures monotone`, `ensures gone` | A successful free makes the handle stale. Stale handles stay stale. | It does not say that the world removes the components. | the generation does not rise |
| `engine/rb_ecs/src/index_map.rt:11` | `IndexMap` | `invariant exact` | The sparse table and the key list always agree. | It says nothing about component values. | see swap_remove |
| `engine/rb_ecs/src/index_map.rt:18` | `new` | `ensures empty` | A new map has no keys. | Nothing more. | - |
| `engine/rb_ecs/src/index_map.rt:24` | `len` | `ensures` | The result is the number of keys. | Nothing more. | - |
| `engine/rb_ecs/src/index_map.rt:31` | `keys` | `ensures` | The result is the key list. | It does not say that the order is the insertion order. | - |
| `engine/rb_ecs/src/index_map.rt:37` | `key_at` | `ensures` | The result is the key at the position, or nothing. | Nothing more. | - |
| `engine/rb_ecs/src/index_map.rt:44` | `position` | `ensures found`, `ensures inside`, `ensures missed` | A position names the key. `None` means that no position names it. | It says nothing about the cost of the search. | - |
| `engine/rb_ecs/src/index_map.rt:61` | `push` | `ensures placed`, `ensures kept` | A successful push adds the key at the end. A failed push changes no key. | It does not say when a push fails. | - |
| `engine/rb_ecs/src/index_map.rt:84` | `swap_remove` | `ensures taken`, `ensures inside`, `ensures shorter`, `ensures moved`, `ensures kept` | The named key leaves, the last key takes its place, and the list is one shorter. | It says nothing about the result when the key is absent beyond these clauses. | the moved key keeps its old entry |
| `engine/rb_ecs/src/messages.rt:35` | `send` | `ensures kept`, `ensures appended`, `ensures same_ids` | A message goes to the end of the new buffer. Ids do not move. | It does not say that a reader reads it. | - |
| `engine/rb_ecs/src/messages.rt:59` | `at_offset` | `ensures got`, `ensures past` | The result is the retained message at the offset, or nothing past the end. | Nothing more. | - |
| `engine/rb_ecs/src/messages.rt:76` | `next` | `ensures forward`, `ensures once`, `ensures drained` | A cursor never goes back, so it reads an id once. `None` means that nothing retained is left. | It does not say that no message was dropped before the read. | the cursor does not move |
| `engine/rb_ecs/src/messages.rt:107` | `update` | `ensures rotated` | The buffers rotate and the start id advances, or nothing changes. | It does not say which of the two occurs. | removed the append; wrong start; removed the clear |
| `engine/rb_ecs/src/sparse.rt:15` | `Dense` | `invariant aligned` | Generations and ticks have the same length as the keys. | It says nothing about their values. | - |
| `engine/rb_ecs/src/sparse.rt:26` | `new` | `ensures empty` | A new column is empty, and its values and keys have the same length. | Nothing more. | - |
| `engine/rb_ecs/src/sparse.rt:32` | `position` | `ensures owner`, `ensures inside` | A position names the entity index and generation. | It does not say that a live entity with the component has a position. | - |
| `engine/rb_ecs/src/sparse.rt:50` | `push` | `ensures grew`, `ensures kept` | A successful push adds one key. A failed push adds none. | It says nothing about the stored ticks. | - |
| `engine/rb_ecs/src/sparse.rt:64` | `rewrite` | `ensures same` | A rewrite does not change the keys. | It says nothing about the generation it writes. | - |
| `engine/rb_ecs/src/sparse.rt:81` | `take` | `ensures inside`, `ensures shorter`, `ensures kept` | A successful take removes one key. A failed take removes none. | It does not say which key leaves. | - |
| `engine/rb_ecs/src/sparse.rt:127` | `new` | `ensures aligned` | A new column is empty, and its values and keys have the same length. | Nothing more. | - |
| `engine/rb_ecs/src/sparse.rt:146` | `position` | `ensures owner` | A position names the entity index and generation. | It does not say that a live entity with the component has a position. | - |
| `engine/rb_ecs/src/sparse.rt:232` | `insert` | `ensures aligned` | Values and keys stay the same length. | It does not say that the value goes to the given entity. | - |
| `engine/rb_ecs/src/sparse.rt:260` | `remove` | `ensures aligned` | Values and keys stay the same length. | It does not say that the value returned belongs to the entity. | values shortened by two |

### rb_fuzzy

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_fuzzy/src/lib.rt:33` | `places` | `ensures complete` | A match has one place for each letter of the query. | It does not say that the places are in order or hold those letters. A test checks examples. | returns a partial match |

### rb_gizmos

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_gizmos/src/lib.rt:81` | `clear` | `ensures lines`, `ensures labels` | After the call there are no lines and no labels. | Nothing more. | - |
| `engine/rb_gizmos/src/lib.rt:90` | `line` | `ensures kept` | Below 65536 lines, a call adds one line. | It does not say which points the line has. | the line is pushed twice |

### rb_gpu

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_gpu/src/encode.rt:7` | `put_u32` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:17` | `put_f32` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:23` | `put_bytes` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:32` | `head` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:40` | `open` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:49` | `resize` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:57` | `present` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:64` | `capture` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:70` | `mesh` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:81` | `texture` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:93` | `update_texture` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:105` | `target` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:119` | `buffer` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:127` | `write_buffer` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:136` | `pipeline` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:147` | `begin_pass` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:162` | `bind_texture` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:170` | `bind_buffer` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:181` | `draw` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:194` | `draw_list` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:203` | `draw_arrays` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:212` | `scissor` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:222` | `timer_begin` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:229` | `timer_end` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:236` | `destroy` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:243` | `resolve` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/encode.rt:251` | `copy` | `ensures` | The encoder adds exactly the stated number of bytes. | It does not say that the bytes have the right values. Tests check round trips. | - |
| `engine/rb_gpu/src/validate.rt:43` | `draw_fits` | `ensures` | `true` means that the index range and the vertices are inside the mesh. | `false` promises nothing. | `<` to `<=`; removed the vertex test |
| `engine/rb_gpu/src/validate.rt:50` | `word_at` | `requires`, `ensures value` | A word that is read is the word at that place. | A missing word promises nothing. | - |
| `engine/rb_gpu/src/validate.rt:63` | `record_fits` | `requires`, `ensures fits` | `true` means that the record asks only for indices inside the mesh. | `false` promises nothing. It says nothing about vertices. | - |
| `engine/rb_gpu/src/validate.rt:74` | `range_fits` | `ensures` | `true` means that the byte range is inside the capacity. | `false` promises nothing. | - |
| `engine/rb_gpu/src/validate.rt:123` | `slot` | `ensures at` | The result is the slot of the id, or empty. | It does not say that an empty result means a free id. | - |
| `engine/rb_gpu/src/validate.rt:148` | `need_pipeline` | `ensures live` | Success means that the id is a live pipeline. | A refusal promises nothing. | - |
| `engine/rb_gpu/src/validate.rt:158` | `need_sampled` | `ensures live` | Success means that the id can be sampled. | A refusal promises nothing. | - |
| `engine/rb_gpu/src/validate.rt:169` | `need_target` | `ensures live` | Success means that the id is a target or zero. | It says nothing about the layer. | - |
| `engine/rb_gpu/src/validate.rt:181` | `need_range` | `ensures live` | Success means that the range is inside a live buffer. | A refusal promises nothing. | - |
| `engine/rb_gpu/src/validate.rt:192` | `need_mesh_range` | `ensures live` | Success means that the draw range is inside a live mesh. | A refusal promises nothing. | - |
| `engine/rb_gpu/src/validate.rt:203` | `check_draw` | `ensures live` | Success means a live pipeline and a mesh that holds the range. | It says nothing about bound textures or buffers. | - |
| `engine/rb_gpu/src/validate.rt:214` | `check_list` | `ensures live` | Success means a live pipeline and a live mesh. | It does not state the ranges of the records. | - |
| `engine/rb_gpu/src/validate.rt:272` | `update` | `ensures live` | Success means that the id is a live texture. | It does not state the rectangle limits. | - |
| `engine/rb_gpu/src/validate.rt:291` | `pass` | `ensures live` | Success means that each attachment is a target or zero. | It does not say that formats or sizes agree. | - |
| `engine/rb_gpu/src/validate.rt:303` | `bind` | `ensures live` | Success means that the range is inside a live buffer. | It says nothing about alignment. | - |
| `engine/rb_gpu/src/validate.rt:312` | `resolve` | `ensures live` | Success means that source and destination are targets. | It does not say that sizes agree. | - |
| `engine/rb_gpu/src/validate.rt:323` | `copy` | `ensures live` | Success means that source and destination are targets. | It does not say that sizes agree. | - |
| `engine/rb_gpu/src/validate.rt:356` | `resource` | `ensures sampling` | A texture command that is accepted has only known flag bits (below 16). | It says nothing about the other commands or what the flags do. | - |
| `engine/rb_gpu/src/validate.rt:392` | `accept` | `ensures draw`, `ensures sampling`, `ensures sync`, `ensures list`, `ensures arrays`, `ensures texture`, `ensures buffer`, `ensures write`, `ensures update`, `ensures pass`, `ensures resolve`, `ensures copy` | An accepted command names live resources of the right kind. Draws stay inside their mesh. | It says nothing about what the driver or the GPU does. | see draw_fits |

### rb_input

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_input/src/buffer.rt:20` | `next_slot` | `ensures` | The next slot is below 8. | It does not say that the slots rotate in order. | - |
| `engine/rb_input/src/event.rt:71` | `encode` | `ensures down`, `ensures up`, `ensures moved`, `ensures look`, `ensures wheel`, `ensures typed`, `ensures focus` | Each input gets its stated kind and fields. | It says nothing about the unused fields beyond the clauses. | - |
| `engine/rb_input/src/event.rt:91` | `decode` | `ensures down`, `ensures up`, `ensures moved`, `ensures look`, `ensures wheel`, `ensures typed`, `ensures focused`, `ensures unfocused` | Each stated kind gives its input. | It says nothing about input from X11. | a release decodes as a press |
| `engine/rb_input/src/event.rt:114` | `through_the_wire` | `ensures` | Encode and then decode gives the same input. | It says nothing about the file that stores the records. | see decode |
| `engine/rb_input/src/gamepad.rt:31` | `deflection` | `ensures bounded` | A stick value is 1000 at most. | It says nothing about the dead zone. | - |
| `engine/rb_input/src/record.rt:22` | `put_word` | `ensures` | The writer adds 4 bytes. | It does not say which bytes. | - |

### rb_inspector

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_inspector/src/lib.rt:46` | `step_cursor` | `ensures inside` | With one item or more, the cursor stays in the list. | It does not say which item comes next. | the wrap test is removed |

### rb_lanes

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_lanes/src/lib.rt:25` | `load_f32x8` | `requires`, `ensures` | With 8 elements in range, the result is those 8 elements. | It says nothing about CPU instructions or speed. | - |
| `engine/rb_lanes/src/lib.rt:33` | `store_f32x8` | `requires` | The caller must give 8 elements in range. | No clause says what the function writes. | - |
| `engine/rb_lanes/src/lib.rt:41` | `store_u32x8` | `requires` | The caller must give 8 elements in range. | No clause says what the function writes. | - |

### rb_math

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_math/src/vec.rt:45` | `from_array` | `ensures first_three` | The vector keeps the three array values. | It says nothing about the fourth lane. | swapped two lanes |
| `engine/rb_math/src/vec.rt:53` | `to_array` | `ensures first_three` | The array is the first three lanes. | Nothing more. | swapped two lanes |

### rb_mesh

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_mesh/src/builder.rt:46` | `triangle` | `ensures whole` | A triangle is added only if all three indices name vertices. A refusal changes no index. | It says nothing about winding or area. | skipped the check of the third index |
| `engine/rb_mesh/src/shapes.rt:27` | `count` | `ensures high` | A segment count is 1024 at most. | It does not state the lower limit. | - |

### rb_noise

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_noise/src/lib.rt:11` | `wrap` | `ensures inside` | The table index is below 256. | It does not say that the noise is smooth or bounded. | modulo 257 |

### rb_pbr

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_pbr/src/assets.rt:114` | `put2` | `ensures` | The writer adds exactly the stated number of bytes of the GPU vertex format. | It does not say that the bytes have the right values or order. | put_skin drops the fourth joint |
| `engine/rb_pbr/src/assets.rt:121` | `put3` | `ensures` | The writer adds exactly the stated number of bytes of the GPU vertex format. | It does not say that the bytes have the right values or order. | put_skin drops the fourth joint |
| `engine/rb_pbr/src/assets.rt:129` | `put4` | `ensures` | The writer adds exactly the stated number of bytes of the GPU vertex format. | It does not say that the bytes have the right values or order. | put_skin drops the fourth joint |
| `engine/rb_pbr/src/assets.rt:138` | `put_vertex` | `ensures` | The writer adds exactly the stated number of bytes of the GPU vertex format. | It does not say that the bytes have the right values or order. | put_skin drops the fourth joint |
| `engine/rb_pbr/src/assets.rt:148` | `put_joint` | `ensures` | The writer adds exactly the stated number of bytes of the GPU vertex format. | It does not say that the bytes have the right values or order. | put_skin drops the fourth joint |
| `engine/rb_pbr/src/assets.rt:157` | `put_skin` | `ensures` | The writer adds exactly the stated number of bytes of the GPU vertex format. | It does not say that the bytes have the right values or order. | put_skin drops the fourth joint |
| `engine/rb_pbr/src/lib.rt:155` | `next_scale` | `ensures bounded` | The render scale stays from 50 to 100. | It does not say that the frame time reaches the target. | - |
| `engine/rb_pbr/src/shadow.rt:34` | `now_drawn` | `ensures marked` | After a draw, the cache holds the version and marks all six faces. | It does not say that the GPU drew the faces. | - |

### rb_physics

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_physics/src/debris.rt:105` | `spawn` | `ensures capped`, `ensures` | The debris count does not pass the capacity, and the capacity does not change. | It says nothing about which body is replaced or the motion. | `<` to `<=` |

### rb_physics2d

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_physics2d/src/grid.rt:6` | `grid_index` | `ensures inside` | With one cell or more, the index is in the row. | It does not say that it is the nearest cell. | returns `count` past the end |
| `engine/rb_physics2d/src/grid.rt:24` | `cell_of` | `ensures column`, `ensures row` | The column and the row are in the grid. | It does not say that the cell holds the point. | - |

### rb_pick

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_pick/src/lib.rt:182` | `closest` | `ensures inside` | A result is an index in the list. | It does not say that the hit is the closest one. Tests check that. | removed the last range check |

### rb_platform

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_platform/src/pulse_wire.rt:31` | `put_u32` | `ensures` | The writer adds exactly the stated number of bytes. | It does not say that PulseAudio accepts the message. | - |
| `engine/rb_platform/src/pulse_wire.rt:41` | `put_descriptor` | `ensures` | The writer adds exactly the stated number of bytes. | It does not say that PulseAudio accepts the message. | - |
| `engine/rb_platform/src/wire.rt:5` | `put_u8` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:11` | `put_u16` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:19` | `put_u32` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:29` | `put_bytes` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:38` | `put_pad` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:54` | `words` | `requires` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:60` | `setup` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:73` | `create_window` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:92` | `map_window` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:101` | `create_gc` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:113` | `named` | `requires`, `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:128` | `change_property_bytes` | `requires`, `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:146` | `change_property_u32` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:160` | `enable_big_requests` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:168` | `get_keyboard_mapping` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:180` | `get_input_focus` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:189` | `put_image_head` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:208` | `warp_pointer` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:223` | `hidden_cursor` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:266` | `set_cursor` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:278` | `grab_pointer` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:293` | `ungrab_pointer` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:303` | `net_wm_state` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:324` | `change_property_icon` | `requires` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:344` | `open_font` | `requires`, `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:360` | `glyph_cursor` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:379` | `set_selection_owner` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:390` | `convert_selection` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:404` | `take_property` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |
| `engine/rb_platform/src/wire.rt:419` | `selection_notify` | `ensures` | Each X11 request writer adds exactly the stated number of bytes. | It does not say that the bytes are a correct request. | put_u8 writes a second byte |

### rb_post

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_post/src/ui.rt:25` | `put4` | `ensures` | The writer adds 16 bytes. | It does not say which bytes. | - |
| `engine/rb_post/src/ui.rt:35` | `pack` | `ensures` | One quad adds 80 bytes. | It does not say that the shader reads them correctly. | dropped the texture word |
| `engine/rb_post/src/ui.rt:51` | `quad_bytes` | `ensures fits` | The result fits in the quad buffer of 655360 bytes. | It does not say which quads are left out. | - |

### rb_random

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_random/src/lib.rt:31` | `below` | `ensures inside` | With `n` above zero, the result is below `n`. | It does not say that the results are random or even. | returned any `u32` |
| `engine/rb_random/src/lib.rt:41` | `between` | `ensures from_low`, `ensures under` | The result is `low` or more, and below `high` if the range is not empty. | It says nothing about the distribution. | - |

### rb_reflect

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_reflect/src/lib.rt:105` | `set` | `ensures same_count` | A change never adds or removes an entry. | It does not say which entry changes, or that the value changes. | `set` also adds an entry |

### rb_remote

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_remote/src/lib.rt:34` | `room` | `ensures bounded` | A request line cannot pass 65536 bytes. | It says nothing about the number of requests or clients. | the used bytes are not subtracted |

### rb_render

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_render/src/graph.rt:17` | `plan` | `ensures` | The plan has one answer for each pass. | It does not say that the answers are correct. Tests check that. | - |
| `engine/rb_render/src/ui.rt:115` | `push` | `ensures` | A push adds one quad. | It does not say which quad. | the quad is pushed twice |
| `engine/rb_render/src/ui.rt:122` | `rect` | `ensures` | A rectangle adds one quad. | It says nothing about its position. | - |
| `engine/rb_render/src/ui.rt:129` | `image` | `ensures` | An image adds one quad. | It says nothing about its texture. | - |

### rb_scene

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_scene/src/lib.rt:107` | `parent_ok` | `ensures earlier` | `true` means that the parent comes before the node. | `false` promises nothing. | a node may be its own parent |
| `engine/rb_scene/src/lib.rt:193` | `add_entity` | `ensures refused` | A refused entity does not change the list. | It does not say that an accepted entity is added. | a refused entity is added |

### rb_settings

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_settings/src/lib.rt:21` | `clamp_to` | `ensures inside` | With a valid range, the result is in the range. | It does not say that a value in the range is kept. | a value above `high` is kept |
| `engine/rb_settings/src/lib.rt:85` | `int` | `ensures inside` | With a valid range, a setting is in the range. | It does not say that the result comes from the file. | see clamp_to |

### rb_sprite

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_sprite/src/anim.rt:13` | `step` | `ensures inside` | With one frame or more, the frame number is in range. | It does not say which frame plays. | - |
| `engine/rb_sprite/src/canvas.rt:108` | `below` | `ensures inside` | With a count above zero, the value is below the count. | Nothing more. | returns the value |
| `engine/rb_sprite/src/canvas.rt:116` | `cell` | `ensures column`, `ensures row` | The column and the row are in the atlas. | It does not say which cell has the index. | the row is not reduced |
| `engine/rb_sprite/src/canvas.rt:205` | `push` | `ensures one` | A push adds one sprite. | It does not say where the sprite is drawn. | a push is conditional |
| `engine/rb_sprite/src/canvas.rt:303` | `upscale` | `ensures sized` | A result has the size of the larger picture. | It says nothing about the pixels. | removed the size check |

### rb_tasks

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_tasks/src/lib.rt:20` | `chunk_len` | `ensures positive`, `ensures covers` | A chunk has one item or more, and the chunks cover the list. | It does not say that each item is visited once. A test checks that. | rounds down |

### rb_text

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_text/src/atlas.rt:30` | `shelf_place` | `ensures inside` | A returned place is wholly inside the atlas. | It does not say that places do not overlap. | ignored the glyph width |
| `engine/rb_text/src/atlas.rt:95` | `take_dirty` | `ensures inside` | The dirty row range ends at 4096 or less. | It does not say that all changed rows are in it. | - |
| `engine/rb_text/src/lib.rt:264` | `decode` | `ensures forward` | Inside the data, the read position advances. | It does not say that the character is correct. | - |

### rb_transform

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_transform/src/propagate.rt:211` | `push_all` | `ensures paired` | Each child is stacked once with the parent global transform. | It does not say that the whole tree is correct. A test checks that. | a child is stacked twice |

### rb_ui

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_ui/src/anim.rt:16` | `ease` | `ensures bounded` | The eased value is 1000 at most. | It does not say that the value rises with time. | - |
| `engine/rb_ui/src/layout.rt:31` | `clamp_into` | `ensures left`, `ensures top`, `ensures right`, `ensures bottom` | The result is inside the parent. | It does not say that the result is near the requested place. | the child keeps its width |
| `engine/rb_ui/src/layout.rt:50` | `share` | `ensures` | A share is not more than the free space. | It does not say that the shares add to the free space. | - |
| `engine/rb_ui/src/layout.rt:62` | `inner` | `ensures` | The inner size is not more than the outer size. | It does not say that the padding is kept. | - |
| `engine/rb_ui/src/soft.rt:68` | `byte_of` | `ensures` | The result is 255 at most. | It says nothing about rounding. | - |

### rb_utils

| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |
|---|---|---|---|---|---|
| `engine/rb_utils/src/lib.rt:94` | `bit_of` | `ensures inside` | With a filter of one bit or more, the bit is inside the filter. | It does not say that the filter never forgets. A test checks that. | one added to the bit |
<!-- end contracts -->

## Trusted base

A proof here is true only if all the items below are correct.

| Item | Why you trust it |
|---|---|
| Rattle checker and compiler, commit `3237c14` | it checks the proofs and makes the program |
| The prebuilt compiler binary | this project did not build it from source |
| The Rust front end inside Rattle | it reads and types the source |
| The Rattle `std` library, its `unsafe` code and its contracts | all crates use it |
| Linux kernel in WSL2, and Windows with WSLg | they run the program |
| X11 and PulseAudio | rb_platform and rb_audio_device send them bytes |
| Mesa (d3d12), the NVIDIA driver and the GPU | they run the draw commands and the shaders |
| The foreign contracts of rb_gl | `rb_gpu_host` takes them as axioms |

### The compiler binary

The binary comes from a third party: the repository `Divij-Bhoj/rattle-playground`, release `compiler-3237c14`.
`tools/setup.sh` checks its SHA-256 sum before it installs it.
`tools/setup.sh --bootstrap` builds the compiler from source and does not use this binary.
`docs/evidence/compiler_attestation.txt` stores the run of `gh attestation verify` and its result.
The author of this page did not run the command again.
An attestation says which build made a file. It does not say that the compiler is correct.

### The foreign code

Only `engine/rb_gl` has `unsafe` code and foreign functions.
Only `//rb_gpu_host` depends on it, with `axioms = ["rb_gl"]`.
The verdict of `//rb_gpu_host` is thus conditional. No theorem covers what OpenGL does.
The list of axioms is `docs/evidence/rb_gpu_host.verdict.axioms.txt`.
The shaders are text that the GPU compiles at run time. No proof covers them.

The game sends draw commands to `rb_gpu_host` through a pipe.
`rb_gpu` validates the commands, and its contracts cover that validation.

## Commands that check this page

Run these commands from the repository root (on Windows, in Git Bash).
`NAME` is the name of your build workspace.

```
bash tools/wsl.sh tools/agent_build.sh NAME test //...     # build all targets and run all tests, with proofs
bash tools/audit.sh                                        # text check of the binding rules; not a proof
bash tools/check_public.sh                                 # no private paths or files in tracked files
bash tools/wsl.sh tools/evidence.sh                        # write docs/evidence/verdicts.txt again
bash tools/list_contracts.sh --check                       # the contract list agrees with the source
python tools/parity_count.py --check                       # the counts in docs/STATUS.md agree with the tables
python tools/doc_snippets.py --check                       # the code in the guides agrees with the examples
```

The author of this page did not run the command for all targets after the last changes of the other authors.
`tools/evidence.sh` covers only the targets that it names.
On 2026-12-23, `tools/audit.sh` reported `audit: ok`.
To record a verdict with a disk cache, add `--remote_download_outputs=all` to the build.
