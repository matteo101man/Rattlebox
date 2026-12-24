# Lessons from rb_ecs, rb_app, rb_tasks, rb_transform (2026-12-23)

Everything here is from code that built with its proofs.

- A type invariant works well for data structures: `rb_ecs/src/index_map.rt` (`ghost exact: { specs.Exact sparse keys }`),
  answered in `proofs/Lib.antt`. Callers then need no `requires`.
- An invariant that mentions `length` of a `Vec<T>` field in a generic struct asks for `X-is_parametric`. Avoid it:
  put the invariant in a non-generic inner struct, and give the generic methods `ensures` that keep the rest aligned
  (`rb_ecs/src/sparse.rt`).
- `ensures` over several lines: `ensures name {` then the text on the next line.
- A spec tuple `(n : ℕ) × A × B` is flat: `.0`, `.1`, `.2`.
- `slice.get(i)` gives `specs.slice.Gets ..`; `Some(&slice[i])` under a length test gives `get_elem?` and is easier.
- A module under `specs/` must not share its name with a definition in it (`Exact.antt` defining `Exact` failed).
- `#[derive(Drop)]` is needed on enums in a `Vec` of a generic struct, and `Bundle`-like traits need `: Drop`.
- No `Sized` bound in plain Rattle.
- Storing and calling `fn(&mut W)`: add `where fn(&mut W): Unconditional` on the impl. The caller then owes
  "it may panic", so the method needs `panics_only_if { ⊤ }` in a `#![never_panics]` crate.
- `std::thread::scope` with `split_at_mut` and `F: Fn(usize, &mut [T]) + Sync + Unconditional` needed no proof text.
- No int-to-float cast trait: `(x as u32) as f64` is exact and owes nothing, then `.cast()` to `f32`
  (`core::num::casts::FloatCast`).
- `Simd` has no `to_bits` method in scope; compare with `simd_eq(..).all()`.
- A crate can claim `never_panics` only if what it calls does (`rb_math` and `rb_lanes` now do).
- `macro_rules!` can write a whole world with trait impls used across crates (`rb_ecs/src/world.rt`); the game's
  build needed no proof text.

## Round 2 (2026-12-23)

- A trait method cannot carry `panics_only_if` ("unless it is `final`"); the caller of a generic call says it may panic.
- A `macro_rules!` that other crates expand cannot write a contract; put the part that needs one in a library function.
- A `Box<dyn FnOnce>` in an enum makes pushing and dropping the enum possibly panicking. Use a closed enum of events.
- `std::thread::spawn_detached` takes only `'static` closures; a borrowing one gets "a lifetime may not live long enough".
- A `for x in vector` loop that pushes `x` somewhere may need `where T: Drop` on the enclosing function.

## Round 4 (2026-12-23)

- Reflection by `macro_rules!` works across crates with a flat list of `(path, scalar)`; no recursion is needed.
- A system that does IO cannot be added from `Plugin::build`, which is not `#[unconfined]`. Use an own `#[unconfined]`
  method that calls `app.add`.
- A pointer to a generic function (`system(f::<W>)`) asks for `W: 'static`.
- `pub use rb_math as math;` re-exports a crate, and macros of a re-exported crate work from a crate that only
  depends on the umbrella.
- `if parts.len() == n { Some(parts) } else { None }` states a loop's result without a loop invariant.
- A test fixture type that a `macro_rules!` shows in a `pub` item must be `pub`.
- `cat >> /dev/null` in a tool command waits on stdin forever; give every command its input.
