# rb_ecs: mutation checks

Date: 2026-12-23. Each body below was broken on purpose and `bash tools/wsl.sh tools/agent_build.sh ecs build //rb_ecs` was run.
The source was restored afterwards.

## What is proved (`bash tools/wsl.sh tools/agent_build.sh ecs build //rb_ecs`, exit 0)

- Memory safety, and `#![never_panics]` for the crate's own functions (methods that call a game's bundle code say `panics_only_if { ⊤ }`).
- Handles: `free(e)` true makes `e` stale; `alloc` and `free` keep every stale handle stale; `is_alive` of a stale handle is false.
- `IndexMap` type invariant `Exact`: `keys[d] = k` implies `sparse[k] = d`, and `sparse[k] = d != NONE` implies `keys[d] = k`.
  `swap_remove` leaves `take (n-1) (set keys d last)`.
- Columns: generations and ticks are as long as the keys (type invariant); `insert` and `remove` keep the values as long too.
  `position(e) = d` implies `keys[d] = e.index` and `gens[d] = e.generation`.
- Messages: `next` returns the message with id `max(cursor, start)` and moves the cursor past it, never back; `None` means
  nothing retained is left (below id 2^64-1). `send` appends; `update` either rotates the buffers and adds the dropped
  count to `start`, or changes nothing. So one cursor's ids strictly increase.

Not proved (tested only): that `World::despawn` empties every column, hierarchy consistency, command order, hooks,
queries, change detection.

## swap_remove forgets to re-point the moved key (index map no longer exact)

`engine/rb_ecs/src/index_map.rt`: `self.sparse[m] = d as u32;` became `(removed)`. Build exit code 1.

```
error: list a lemma about the terms that it did not look into, or the instance that you need, `grind (h a)` — `grind` found no proof.
error: record `Rattle.rb_ecs.crate.needs.index_map-impl-IndexMap-swap_remove-known-17` has no field `borrow-deref_mut-3` (did you mean `borrow-deref_mut-2`
error: list a lemma about the terms that it did not look into, or the instance that you need, `grind (h a)` — `grind` found no proof.
error: record `Rattle.rb_ecs.crate.needs.index_map-impl-IndexMap-swap_remove-known-17` has no field `borrow-deref_mut-3` (did you mean `borrow-deref_mut-2`
bazel exit 1
```

## free does not raise the generation (a freed handle would resolve again)

`engine/rb_ecs/src/entity.rt`: `self.generations[at] = next;` became `self.generations[at] = generation;`. Build exit code 1.

```
error: list a lemma about the terms that it did not look into, or the instance that you need, `grind (h a)` — `grind` found no proof.
error: list a lemma about the terms that it did not look into, or the instance that you need, `grind (h a)` — `grind` found no proof.
error: list a lemma about the terms that it did not look into, or the instance that you need, `grind (h a)` — `grind` found no proof.
error: list a lemma about the terms that it did not look into, or the instance that you need, `grind (h a)` — `grind` found no proof.
bazel exit 1
```

## next does not move the cursor (a message would be read twice)

`engine/rb_ecs/src/messages.rt`: `cursor.next += 1;` became `(removed)`. Build exit code 1.

```
error: `messages-impl-Messages-M-next` has goals that its tactic doesn't prove
    goal returns-clause-once, line 102 : ⟦(m : _) → result ≡ Some m → (cursor.new.next ≡ max cursor.old.next self.now.start + 1) × (get_elem? (self.now.older ++ self.now.newer) (max cursor.old.next self.now.start - self.
error: `messages-impl-Messages-M-next` has goals that its tactic doesn't prove
    goal returns-clause-once, line 102 : ⟦(m : _) → result ≡ Some m → (cursor.new.next ≡ max cursor.old.next self.now.start + 1) × (get_elem? (self.now.older ++ self.now.newer) (max cursor.old.next self.now.start - self.
bazel exit 1
```

## remove shortens the values by two (arrays no longer aligned)

`engine/rb_ecs/src/sparse.rt`: `let value = self.values.swap_remove(d);` became `let value = self.values.swap_remove(0);
        let _ = self.values.pop();`. Build exit code 1.

```
error: `sparse-impl-SparseSet-T-remove` has goals that its tactic doesn't prove
    goal returns-clause-aligned, line 252 : ⟦length self.old.values ≡ length self.old.dense.map.keys → length self.new.values ≡ length self.new.dense.map.keys⟧ where self = args.self
error: `sparse-impl-SparseSet-T-remove` has goals that its tactic doesn't prove
error: `sparse-impl-SparseSet-T-remove` has goals that its tactic doesn't prove
```

## Benchmarks (`... run //examples/ecs_bench`, 2026-12-23, 20 threads, load average about 13 from other builds)

Best of 7, ns per entity at 10k / 100k: spawn (2 components) 26 / 34; query mut+ref 3.6 / 5.2; changed filter with no
match 1.5 / 1.9; one column `values_mut` 0.4 / 0.8; insert a component 8.8 / 11.5; queued insert and apply 16 / 34;
remove 6.7 / 8.2; despawn 34 / 40. `par_chunks` empty call: 47, 80, 131, 278 us for 2, 4, 8, 16 chunks.
100k items of 64 vector adds: 2197 us on 1, 1144 on 2, 632 on 4, 613 on 8, 823 on 16.

## Mutation check: `Messages::update` (2026-12-23)

Command for each: `bash tools/wsl.sh tools/agent_build.sh ecs build //rb_ecs:rb_ecs`, with `src/messages.rt` changed
as described, then restored (the restored build succeeds). All three were refused with
"`messages-impl-Messages-M-update` has goals that its tactic doesn't prove ... goal returns-clause-rotated".

- the `older.append(&mut newer)` line removed
- `start` advanced to a different value
- the `older.clear()` line removed

## Round 2 (2026-12-23)

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_ecs:rb_ecs_test`: passed, with proofs on. The features added in this round have known-answer tests in `src/tests.rt`; they add no new functional contract.
