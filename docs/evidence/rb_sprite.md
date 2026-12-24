# rb_sprite, rb_physics2d, examples/blocks: evidence (2026-12-23)

## Contracts

- `rb_sprite::step`, `cell`: a frame is below the frame count, a cell's column and row are inside the atlas.
- `Canvas::push` adds one item. `upscale`: `Some out` has `width*factor * (height*factor) * 4` bytes.
- `rb_sprite` is `#![never_panics]` except `Canvas::draw`, which calls `rb_render`'s list (no such promise there).
- `rb_physics2d` is `#![never_panics]`; `grid_index` and `Grid::cell_of` stay inside the grid, also for NaN.
- `examples/blocks`: `level_of n < 3`, `lose_life l ≤ l`.

The collision functions have no contract; known answers test them.

## Mutations refused

Each in a private copy of the workspace, `bazel build` exit 1.

=== canvas.rt `below`: 'if value < count { value } else { 0 }' -> 'value'
error: `canvas-below` has goals that its tactic doesn't prove (returns-clause-inside)
=== canvas.rt `cell`: '(below(column, columns), below(row, rows))' -> '(column, rows)'
error: `canvas-cell` ... (returns-clause-row)
=== canvas.rt `push`: -> 'if sprite.z >= 0 { self.items.push(sprite); }'
error: `canvas-impl-Canvas-push` ... (returns-clause-one)
=== canvas.rt `upscale`: 'if out.len() != size {' -> 'if false {'
error: `canvas-upscale` ... (returns-clause-sized)
=== rb_physics2d grid.rt: 'count.saturating_sub(1) }' -> 'count }'
error: `grid-grid_index` ... (returns-clause-inside)
=== blocks play.rt: lose_life body -> 'lives.saturating_add(1)'
error: `play-lose_life` ... ⟦result ≤ lives⟧
=== blocks levels.rt: level_of body -> 'n'
error: `levels-level_of` ... ⟦result < 3⟧

One mutation was accepted and rightly so: `step` without its final `below` is still below the count on every
branch, and the prover showed it.

## Tests and runs

`test //rb_sprite:all //rb_physics2d:all //examples/blocks:blocks_test`: PASSED. The game's tests drive the menu,
pause, paddle and mouse, lose three balls, and let the built-in player clear all three levels twice with equal
state hashes.

While `rb_gpu`'s owner was editing it, these ran with a copy of `rb_gpu` from 19:25. Afterwards the same tests and
`build //examples/blocks:lantern_blocks` passed on the tree as it is; `lantern_blocks.verdict` has no axioms file.
The pictures and the timed run are from the build with the older `rb_gpu`. `tools/audit.sh` on the three: ok.

GPU (RTX 3090, WSLg): `run.sh shots` saved nine pictures, looked at; 0 host errors. `run.sh play 4`: 1383 frames
(345 a second, on a machine shared with other work), 0 host errors, sound connected and playing, 0 underflows.
Nobody played it by hand or heard it.
