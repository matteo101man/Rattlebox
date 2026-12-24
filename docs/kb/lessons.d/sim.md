# Facts from the gameplay crates (2026-12-23, all from crates that built with proofs)

- In a `#![never_panics]` crate, a call to a function of a crate that lacks the mark is refused
  ("the contract of `Vec3::add` lets it panic"). This holds for `rb_math` and for `rb_lanes::real`/`plain`.
- `MaybeNan::<f32>::new(x)`, `f32::from_bits`, float lane operators, `to_array`, `swizzle`, `reduce_sum`, `sqrt`,
  `StdFloat::floor/round` and `Vec::push` are accepted under `#![never_panics]`.
- `i32 as u32` owes a goal. Cast the float to `u32` instead: `let n: u32 = MaybeNan::<f32>::new(x).cast();`
  (`core::num::casts::FloatCast`), then use `wrapping_*`.
- Contracts on `&mut self` methods over private fields close by `auto`: `self.old.count ≤ self.old.capacity`.
- A contract over enum arguments closes by `auto`: `defence ≡ types.vitals-Defence.Guarding → ...`.
- Put health-like state in small functions on whole numbers; then each promise needs no lemma.
- A test that subtracts or adds `u32` owes overflow goals: use `saturating_add`.
- `Iterator::zip` owes goals under `#![never_panics]`; count with a variable and use `get`.
- A tuple result is `result.0` in a clause, a tuple-struct field is `field-0`. Clauses take `a ≡ b`, not `==`,
  and have no `≠`; write one clause for each case.
- A binary still owes overflow, NaN, cast and bounds goals: use saturating ops, `get`, `u64::try_from`.
  IO needs `#[unconfined]`.
- `add_system` takes functions that are `#[partial] #[unconfined]` too, but the function that registers them
  must then be so itself ("uses `x`, which may do any IO").
- A `world!` resource that is `Option<T>` can't be compared with `None` unless `T` is `PartialEq`: use `is_none()`.
- While a system holds a borrow of one resource, `world.spawn` is refused: copy what you need out first.
- A mutation check must change what the clause says: a `.min()` the prover doesn't need can be loosened freely.
