# Lessons: asset (2026-12-23, all from crates that build with proofs)

- The zlib example works as a dependency: `@rattle//examples/zlib/zip` (also `.../common`, `.../format`), and its
  theorems can be restated (`ghost { use Rattle.format.specs.Zlib as twin };`). `v.truncate(n)` after
  `Ok(n)` is what turns `take n out` into `out`.
- A loop over a slice proves a "every item" claim with no lemma if the claim carries the bound:
  `(k x : ℕ) → k < length items → get_elem? items k ≡ some x → P x`, loop invariant the same with `k < now.k`.
  Without `k < length items` the exit goal stays open. See rb_asset/specs/Valid.antt.
- Specs over a plain struct use its fields: `from Rattle.rb_data.types use Mesh`, then `length mesh.indices`.
- A generic `const N` function that calls `as_chunks::<N>()` owes `N ≡ 0 → panics`. A `macro_rules!` that makes
  one function for each literal size closes it with nothing written (other fixes not tried).
- Int to float: `FloatCast` has no int source. `f32::from(u8/u16/i8/i16)` and split a `u32` in two halves.
- Attributes are not allowed on closures; call a named `#[unconfined]` function from `thread::spawn(move || ..)`.
- Fork-join without `scope`: recursive `thread::join` over `split_at_mut` (rb_asset/src/parallel.rt); needs
  `R: Send + Drop`.
- Every struct, also a borrowing one (`Bits<'a>`), needs `Drop` or `Copy`, or each `?` near it is refused.
- The scratchpad is shared between agents: put helper scripts in a folder of your own (a `b.sh` was overwritten).
- `cat > file` with no input in the Bash tool hangs the call.
- A trait cannot name `Sized` as a supertrait ("every type has a size"). `pub trait Load: Drop + Send + Sync + 'static`
  compiles (rb_asset/src/server.rt).
- A generic enum that only holds a `Copy` handle still needs `#[derive(Drop)]` to live in a `Vec` field of a
  `#[derive(Drop)]` struct (`Change<T>`).
- `extern crate self as name;` compiles but `tools/audit.sh` reports it as foreign code; `use crate as name;` passes.
- `u8 as usize` and `u16 as usize` in a `match` arm are fine; int to float still needs `f32::from` of a `u8`.
- `world!` takes no doc comments between its resources ("no rule of the macro matches these arguments").
- A `const` table of `&str` needs `const_eval = True` on the rule; `[[u8; 12]; N]` with `*b"..."` does not.
- Two Bazel targets may not give crates of one name even in different packages of the module graph
  (`blocks` collided with `@rattle//examples/zlib/blocks`).
- From a `#![never_panics]` crate, a struct literal gets round another crate's unpromised `new`.
