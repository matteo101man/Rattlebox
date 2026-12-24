# Rattle language: knowledge base for writing a game engine

Sources are relative to the root of the Rattle repository (`~/rb/rattle` after `tools/setup.sh`).
`r/` means `rattle/` inside it.
Labels: **[read]** is the default (taken from the cited file). **[inferred]** is my conclusion, not stated
there. The text was written from the source and was not compiled, so treat each snippet as not built.
Companion file: `rattle-std-os.md`. Where `lessons.md` disagrees, `lessons.md` is right: it has what was compiled.

## 0. Decisions that matter for an engine

1. Put the simulation core (math, ECS storage, systems) in plain `.rt`, and IO glue in small
   `#[unconfined] #[partial]` functions or a `.rs` dialect crate. [inferred]
2. Do not design the ECS around `TypeId`/`Any` over generic columns. A proof can't be generated for an
   `Any` bound on a type with arguments (section 9). Use a macro-generated, closed-world `World` struct.
3. Iterate with `proved = False`, `o3 = True`, then prove (`skills/rattle/references/large.md`).
4. Start a plain crate's root with `#![targets("x86_64-linux")]`, else goals also cover 32-bit `usize`
   (`skills/rattle/SKILL.md`).
5. Split crates at about 1000 lines: an edit reproves the whole crate, and each declaration has a step limit
   that can't be raised (`skills/rattle/references/large.md`, `r/docs/REFERENCE.md`).

## 1. Plain Rattle and the Rust dialect

Sources: `r/tests/dialect/README.md`, `r/docs/GUIDE.md`.

| | Plain `.rt` | Dialect (`.rs`, or `#![dialect(Rust)]`) |
|---|---|---|
| overflow, `/0`, bad shift, bad index | proof goal, no runtime check | runtime check, abort |
| integer `as` | goal if lossy | truncates |
| float to int `as` | goal | saturates |
| float NaN | must be proved absent from operators | allowed |
| drop | linear: `#[derive(Drop)]`, `T: Drop` | implicit |
| `F: Fn()`, `dyn Fn()` | may owe a goal when called | `Unconditional` implied |
| `Ord`, `Hash`, `HashMap` | lawful traits | `std::lang::rust` loose versions, no laws |
| contracts, ghost code | yes | not allowed in `.rs` |
| `cfg` | only `cfg(test)` | full `cfg`, `cfg_attr`, `cfg!` |

- Both give the same guarantee of memory safety and no UB: the dialect is sugar over Rattle, and its
  programs get ordinary verdicts. The desugaring itself is trusted.
- The dialect still needs proofs for: calls with a `requires`; overrides of iterator `count/last/nth`;
  claims that something ends or never panics.
- A dialect module's submodules are dialect too, unless one says `#![dialect(Rattle)]`. A `.rt` submodule of
  a `.rs` file is plain.
- A crate whose root is `.rs` is unconfined (may print, may do IO, promises nothing about IO). For a dialect
  library use a plain root `mod all; pub use all::*;` and put `#![dialect(Rust)]` in that module.
- Each calls the other directly, traits included (`r/tests/dialect/mixed/src/{main,ported}.rt`). Plain
  traits' bounds stay explicit, so an impl of a plain trait can't drop an unbounded `T`.
- Passing one dialect's `dyn A` as the other's is refused. Collections differ: loose `HashMap` converts by
  `from_native`/`into_native`.
- Macro output takes the settings of the module that *calls* the macro.
- Dialect refusals that bite: `union`, `get_unchecked_mut` on `Pin`, constants depending on a generic
  parameter, a written `clone_from` (`r/tests/dialect/README.md`, Limits).
- Lookup gotcha: library extra methods can win over your trait's (`try_push`, `sort`, `sqrt`). Call
  `Trait::name(&v)` to be sure.

## 2. Contracts: what each level promises

Source: `r/docs/GUIDE.md`, `r/docs/REFERENCE.md`.

| Written | Promise |
|---|---|
| nothing | no UB. May panic or diverge. No IO of its own |
| `requires { .. }` / `ensures { .. }` | precondition proved by callers / postcondition proved by the body |
| `#[never_panics]` | no panic |
| `#[total]` | terminates and no panic. Can't do IO |
| `#[partial]` | opts out of an enclosing `#![total]` |
| `#[unconfined]` | may do any IO, print, panic with a message. Needed for `println!` and sockets |
| `requires io`, `ensures io`, `always io` | claims about the IO trace |

- Crate-wide: `#![total]`, `#![never_panics]`.
- A `dyn` call loses totality. A `#[total]` `main` can't do IO, and deadlock freedom comes only with it, so
  a real game's `main` can't claim it. Libraries it calls can still be `#[total]`. [last sentence inferred]
- A verdict says nothing about speed. A panic aborts (SIGILL), stack overflow traps (SIGTRAP).

## 3. What is proved automatically, and what fails

Sources: `skills/rattle/SKILL.md`, `skills/rattle/references/errors.md`, `r/docs/GUIDE.md`.

Goals arise from `+ - *` neg, `/ %`, shifts, `a[i]`, `&a[i..j]`, lossy `as`, float operators (no NaN), a
call's `requires`, `ensures`, and termination/no-panic marks. The default tactic `auto`
(`Rattle.core.specs.Lemmas.Auto`) closes goals about lengths, integer bounds and bit bounds. It has **no**
`drop`, `++` or `get_or` laws, and does no induction.

Easy: loops `for &x in xs` with a spec recursing on the list; bounds following from an `if`; `%`/mask
bounds. Hard or impossible:

| Symptom | Workaround |
|---|---|
| float arg may be NaN, so `a * 2.0` unprovable | `MaybeNan<f32>`, or dialect (section 6) |
| `.filter(..).count()`, adapter chains | plain `for` loop with invariant |
| closure for `map`/`filter` needs facts about items; captured `&mut` lost | `for i in 0..n` index loop, or `for`/`fold` |
| `dyn` loses totality and trait ghost members | generics `<B: S>`, or an enum of impls |
| generic `#[never_panics]` assumes all bound methods can panic | `panics_only_if { ⊥ }` |
| generic slices may hold zero-sized items, so `a.len() + b.len()` overflows | `requires { length a.now + length b.now < 2 ^ 32 }` |
| contracts don't see inside `Cell` | pass `&mut` |
| `omega` fails after `for i in a..b` | `grind_qf` or default tactic |
| 200-arm `match`: "exceeds antt's step or memory limit" | `return` in each arm, or split |
| plain `pub f` in specs is opaque | `abbrev pub f` |
| pattern name binds fresh, so `Some LIMIT` matches anything | `result ≡ Some types.LIMIT` |
| some valid code: "compiler bug: proof generated doesn't check" | see forms in `r/compiler/proving/proof-terms/README.md` |

Never make a proof pass by weakening a contract or adding `proved = False` unless that is the intent
(`skills/rattle/SKILL.md`). Break the body on purpose and check that the build refuses it.

### Views in clauses (`SKILL.md`)

`u8..u64,usize` = `ℕ` (`-` stops at 0); signed = `ℤ` (`x <ℤ pos 100`); `bool` = `Bool` (`b ≡ true`);
`Vec<T>`, `[T;N]` = `List T`; `f64` = `Float` (default tactic knows nothing of it); `&str`, `String` = bytes;
`&T` = `x.now`; `&mut T` = `x.old`, `x.new`; `Box<T>` = `T`; enum variant = `types.V`.

## 4. Loops and invariants cookbook

Sources: `skills/rattle/SKILL.md`, `r/docs/REFERENCE.md` ("A loop"). AnTT files do not import anything by
themselves: paste the import block from `SKILL.md` ("A whole crate") into each.

```rattle
// src/lib.rt
#![targets("x86_64-linux")]
#[total]
pub fn find(items: &[u32], key: u32) -> Option<usize>
    ensures hit { (i : ℕ) → result ≡ Some i → item_at items.now i ≡ Some key }
    ensures miss { result ≡ None → (i : ℕ) → item_at items.now i ≢ Some key }
{
    let mut i = 0;
    while i < items.len() { if items[i] == key { return Some(i); } i += 1; }
    None
}
ghost { from native.List use get_elem? as item_at };
```

```antt
-- proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.sift.crate.given use find-given
-- + the import block
abbrev pub find {𝓁} : find-given {𝓁, _}
find = record {
  loop-i = λ now. (j : ℕ) → j < now.i → get_elem? now.items.now j ≢ Some now.key;
  loop-i-measure = λ now. length now.items - now.i;
}
```

```antt
-- proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.core.specs.Lemmas.Auto use auto
pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

Rules:
- Loop name = `for` variable or first variable of the condition; label `'scan: while` gives field `scan`.
- `while`/`loop` in total code needs `loop-i-measure`; `for` usually not.
- Over a slice, `now.x-iterator` is what is left (easiest proofs). Over `a..b`: `now.i`, `now.i-end`.
  Example invariant: `loop-x = λ now. now.kept ++ below now.limit now.x-iterator ≡ below now.limit now.items.now`.
- `&` variable: `now.xs.now` in an invariant, `now.xs` in a measure. `&mut`: `now.v.old` current,
  `now.args.v.old` entry, measure sees `now.v`.
- A loop keeps only what its invariant says: restate bounds, lengths, struct invariants.
- Modeled `self`: `now.fields_of-self.n`. Methods are `impl-TYPE-name`.
- Generic function: `abbrev pub f {𝓁} : (g : _) → f-given {𝓁, _} g`. Recursive total fn: give `f-size`.
- Iterate with `.dev`; output names each open goal and the text to paste. Don't guess names.

Extra rule sets (add to `default_tactic`): `with_elements`, `with_lists`, `with_powers`
(`Rattle.core.specs.Lemmas.Auto`), `with_iterators` (`Rattle.alloc.specs.Lemmas.Collecting`), `with_maps`
(`Rattle.std.specs.Lemmas.Lookups`), `lanes` (`Rattle.core.specs.Lemmas.Numbers.Simd`).

## 5. Casts

Sources: `r/library/core/src/num/casts.rt`, `r/docs/GUIDE.md`.

- Plain `as` must be proved lossless or in range. Mask first: `(x & 255) as u8`, or `u8::try_from`.
- No-precondition casts: `core::num::casts::FloatCast` (`let n: u32 = x.cast();`), float to int saturating,
  float to float rounding. This is what the dialect's `as` calls. `MaybeNan` casts to and from ints too.
- Integer wrapping: `wrapping_add` etc, or `core::num::Wrapping`.

## 6. Floats and NaN

Sources: `r/library/core/src/num.rt`, `num/floats.rt`, `num/float_values.rt`, `r/tests/programs/quadratic/roots`.

- `+ - * /` on `f32`/`f64` must be proved not to yield NaN. Arguments may be NaN, so even `a * 2.0` is
  open by default. Fix by `requires { specs.IsModerate a ... }`, or switch to `MaybeNan`.
- `core::num::MaybeNan<f32|f64>`: operators have no goals. `new`, `sqrt`, `mul_add`, `abs`, `min`, `max`,
  `floor`, `ceil`, `round`, `trunc`, `is_nan`, `to_bits`.

```rattle
use core::num::MaybeNan;
#[total]
pub fn root_or_nan(a: f64, b: f64, c: f64) -> MaybeNan<f64> {
    let (a, b, c) = (MaybeNan::new(a), MaybeNan::new(b), MaybeNan::new(c));
    let d = b * b - MaybeNan::new(4.0) * a * c;
    (d.sqrt() - b) / (MaybeNan::new(2.0) * a)
}
```

- `m * 2.0` works for `MaybeNan`; `2.0 * m` does not (GUIDE).
- For `f32` write `MaybeNan::<f32>::new(x)`: a bare `MaybeNan::new(x)` picks the `f64` impl (compiled).
- Plain `f32` methods have **no** precondition: `abs sqrt floor ceil round trunc min max copysign mul_add
  recip to_degrees to_radians is_nan is_finite to_bits from_bits` (`num/floats.rt`), and all elementary
  functions (see std file). Plain `f64::sqrt` does require a non-NaN result; the dialect version doesn't
  (`num.rt`, `#[lang = "rust_f64"]`).
- `mul_add`, `hypot`, `sum` and generic `Add` may produce NaN without a goal (GUIDE).
- The logic's float facts need lemmas (`skills/rattle/references/lemmas.md`, Floats). Budget error on paper
  before proving (`large.md`). For a game, proving only "no panic" and using `MaybeNan`/SIMD/dialect avoids
  nearly all float proof work. [inferred]

## 7. SIMD

Sources: `r/library/core/src/simd/`, `r/tests/prover/vectors`, `r/tests/library/simd`,
`r/examples/ray_tracer/lanes`, `r/docs/REFERENCE.md`.

- `use core::simd::prelude::*;` gives `Simd<T,N>` (N a power of 2 up to 64), aliases `u8x1..u8x64`,
  `u16x*`, `u32x*`, `u64x*`, `i*`, `f32x1..f32x64`, `f64x*` [f64 aliases inferred], `Mask`, `Select`,
  `SimdPartialEq/Ord`, `SimdOrd`, `SimdFloat`, `SimdInt`, `SimdUint`, `simd_swizzle!`.
- `splat from_array to_array from_slice copy_to_slice`; memory: `load_or load_select store_select
  gather_or`; masks: `from_bitmask to_bitmask splat any all test first_set select`.
- Compare: `simd_eq/ne/lt/le/gt/ge`; `simd_min/max/clamp`; reductions `reduce_sum/min/max/and/or/xor`.
- `use core::simd::StdFloat;` for `sqrt mul_add floor ceil trunc round exp exp2 ln log2 log10 sin cos`.
- Operators need no proof: ints wrap, float lanes may be NaN. Integer division panics on a zero lane.
- Slow (lane by lane): casts from/to floats, integer division, non-literal swizzle indices
  (`large.md`).
- No `core::arch`, no intrinsics by name. `#[inline(always)]` wrappers and `processor` select the ISA.

```rattle
use core::simd::prelude::*;                         // tests/prover/vectors/src/main.rt
#[never_panics]
fn matching(bytes: &[u8], byte: u8) -> u64
    requires { 16 ≤ length bytes.now }
    ensures { (i : ℕ) → i < 16 → specs.test_bit result i ≡ specs.has_at bytes.now i byte }
{ u8x16::from_slice(bytes).simd_eq(u8x16::splat(byte)).to_bitmask() }
```

Lane wrapper pattern (`examples/ray_tracer/lanes/src/floats.rt`): `pub struct Floats(f32x8)` with a `Model`
whose ghost value is a list of lanes, and `#[inline(always)] pub fn load(list: &[f32], start: usize)
requires { start + 8 ≤ length list.now }` returning `Floats(f32x8::from_slice(list.split_at(start).1))`.
Keep wide loads, stores and lane types in one small crate (`large.md`).

`asm fn` (`r/logic/assembly/README.md`): `asm fn name(..) requires ensures for "x86-64-v3" { specs.code }
{ reference body }`. It only computes on its arguments ("no way out of the language"): no syscalls, calls,
atomics, statics, push/pop, integer division. Needs a proved build to run the machine code; unproved builds
run the reference body. Use last.

CPU level: rule attribute `processor` (e.g. `"x86-64-v4+..."`), `fallback`, `baseline`
(`examples/ray_tracer/processor.bzl`, `demo/BUILD.bazel`, `r/bazel/rules.bzl`).

## 8. Threads, atomics, locks

Sources: `r/library/std/src/thread.rt`, `sync/`, `r/library/std/README.md`, `r/tests/library/threads`,
`r/examples/chunks`, `r/examples/ray_tracer/fast/src/threads.rt`.

- `std::thread`: `spawn`, `spawn_with_stack`, `spawn_detached`, `scope` (`Scope::spawn`), `join(a, b)`,
  `join_with_stack`, `Builder`, `current`, `park`, `park_timeout`, `sleep`, `yield_now`,
  `available_parallelism`, `thread_local!`.
- Cheapest to prove: `thread::join` over `split_at_mut` halves (recursive for N-way).

```rattle
let (front, back) = items.split_at_mut(half * size);   // shape of examples/chunks; contracts elided
thread::join(move || work(front), move || work(back));
```

  With contracts, each closure carries `requires/ensures/panics_only_if`, and a total recursive version
  needs `total_if { 2 < this-call.lock_limit }` (`ray_tracer/fast/src/threads.rt`).
- `F: Fn(..) + Sync`, `T: Send` as in Rust. `spawn` needs `'static + Send`; `spawn` aborts if Linux refuses.
- Scoped: `thread::scope(|s| { s.spawn(move || ..); })`. Plain `Scope` has one lifetime, and the end of the
  scope says nothing about threads not joined. `JoinHandle` has no `is_finished` in plain Rattle (std README).
  Dropping a handle detaches; `join()` returns no `Result`.
- `core::sync::atomic` = `std::sync::atomic`: `AtomicBool, I8..I64, Isize, U8..U64, Usize, Ptr`,
  `Ordering`, `fence`. Every read acquires and every write releases, so only `SeqCst` differs. 64-bit ones
  need a 64-bit target. Invariants over atomics are hand proofs.
- `std::sync`: `Arc`, `ArcDyn`, `Weak`, `Barrier`, `Mutex`, `RwLock`, `Condvar`, `Once`, `OnceLock`,
  `LazyLock`, `KeyedOnce`, `KeyedMutex`. No `mpsc` in plain Rattle (dialect has
  `std::lang::rust::sync::mpsc`), and no timed `Condvar` wait in plain.
- `Mutex::new` has no level and may deadlock; `Mutex<T, Leveled>::with_level` takes a ghost level (given in
  `Invariants.antt`) for deadlock freedom. `lock()` returns the guard, no `Result`.
- `async` is supported; no std executor seen (`r/tests/dialect/executor` has one).
- A job system: a fixed pool of `spawn_detached` workers over `Mutex` + `Condvar`, or per-frame
  `thread::scope`. Per-frame spawn cost is unmeasured. [inferred]

## 9. Traits, generics, dyn, closures: the ECS constraints

Sources: `r/docs/GUIDE.md`, `REFERENCE.md`, `r/library/core/src/any.rt`, `object.rt`,
`r/compiler/proving/proof-terms/README.md` ("What is unsupported"), `r/tests/dialect/{downcasts,dyn_ids}`.

Generics:
- Compiled once (Swift-like), monomorphization optional; 256 MiB table space. Max type depth 128
  (`--@rattle//bazel:max_type_depth`); each 16 tuple fields is a level. Tuples and parameter lists may be any
  length. Associated types, GATs, const generics exist (with limits). Two bounds can't name each other's
  associated types. Unsupported: two traits whose generic methods call each other through bounds.
- `str`, `[T]`, `dyn A` are not types; `&[T]`, `Box<dyn A>` are two-word structs.

`dyn`:
- Allowed: `Box<dyn S + Drop>`, up to 16 traits. Proof limits: no generic method through a `dyn`; no
  opening (by-value self, `Self` elsewhere) a `dyn` whose trait has a supertrait/bound with an argument or
  associated type; loses totality; ghost members lost in fields. In the dialect, `dyn A` gets `Drop`
  implicitly.

Closures:
- `impl Fn(u8) -> u8 + Drop + Unconditional`, `Box<dyn Fn(..) + Drop + Unconditional>`. Calling a closure
  parameter owes its precondition unless `Unconditional`. A capturing `map`/`filter` closure can't use facts
  about items.

`Any` and `TypeId`:
- `core::any`: every `T: Spelled` is `Any`; `TypeId::of::<T: Any>()`, `.fingerprint() -> u64` ("two types may
  share one"), `TypeId: Copy + Eq + Hash`; `is`, `downcast_ref`, `downcast_mut` on `&(dyn Any)`, all
  `#[partial]`. Not `Any`: fn pointers, closures, `dyn` binding lifetimes. `T: 'static` doesn't imply `Any`;
  generic code must ask `T: Any`.
- **Proof limit: "An `Any` bound on `char` or on a type with arguments, such as `Option<u8>`" is
  unsupported.** `r/tests/dialect/dyn_ids` is `proved = False` for this reason.
- Downcasting to non-generic structs/enums, `String`, `usize` gets a verdict (`tests/dialect/downcasts`).
  `Box<dyn Any>::downcast` lives in `alloc/src/object/unproved.rt`, and `dyn Error` downcasts in
  `std/src/error/unproved.rt`: a program reaching those gets no verdict.
- `std::slot::{Slot, Slots}` and `MaybeUninit` exist for raw-ish storage; raw pointers need hand proofs.

Design guidance [inferred from the above]:
1. **Closed world (recommended).** A `macro_rules!` that takes the component list and emits
   `struct World { positions: Vec<Option<Position>>, velocities: ... }`, one accessor trait impl per
   component (`trait Column<C> { fn column(&mut self) -> &mut Vec<..>; }`), and systems as plain generic or
   macro functions. No `TypeId`, full static proofs, easy `thread::join` over disjoint fields.
2. **Open world, proved.** `trait AnyColumn { fn as_any_mut(&mut self) -> &mut dyn Any; .. }` with a
   *non-generic* newtype per component (`struct PositionColumn(Vec<Position>);`, macro-generated), stored in
   `Vec<Box<dyn AnyColumn + Drop>>`, and `downcast_mut::<PositionColumn>()`. Not compiled or verified here.
3. Open world, unproved or dialect: `Box<dyn Any>` of `Column<T>`, as Bevy does. Costs the verdict.
- Variadics: none in the language; implement traits for tuples with `macro_rules!` repetition (std does).
- Queries returning several `&mut`: use separate fields, `split_at_mut`, or `get_disjoint_mut`
  (`core/src/slice/disjoint.rt`).
- Entity ids: indices plus generation counters; avoid references stored in components. [inferred]

## 10. Macros, const, static

Sources: `r/docs/MACROS.md`, `REFERENCE.md`, `proof-terms/README.md`.

- `macro_rules!` (including derive-by-`macro_rules`), may write contracts only for the same crate.
  `rattle expand` shows output. No proc macros. A macro's arithmetic needs proof where called from plain code.
- `const`, `static` exist. `static mut` does not: use atomics, `Mutex`, `OnceLock`, `LazyLock`,
  `thread_local!`. Constants are computed, not proved; those calling the library (`AtomicUsize::new`,
  `size_of`) or `thread_local!` may need `const_eval = True` on the rule.
- Limits: no raw pointer in a const/static; a static with a cell can't start with a reference; tables over
  65,536 scalars or 10,000 other elements unsupported (`[0; 70_000]` repeats are fine).

## 11. Not supported

`r/docs/GUIDE.md`, `REFERENCE.md` ("What is missing"): `union`, `static mut`, `repr(packed)`, `repr(C)` on
enums, `asm!`, `core::arch`, `include_bytes!` (`include_str!` exists), proc macros, build scripts, a package
manager, `GlobalAlloc` (Rattle has `Allocator` + `global_allocator!`), `read_volatile`, `#[link]`,
`extern "system"`, statics in extern blocks, `std::process::Command`, debug info. Foreign code calling in
needs `proved = False`. Calling FFI in a proved build takes the foreign contract as an axiom, and no theorem
covers the executable (`r/compiler/backend/abi/ffi/README.md`). `#[system_call]`/`#[intrinsic]`
declarations are refused outside library crates (`r/compiler/resolve/src/headers/function.rt`).

## 12. Crate layout

Sources: `r/docs/GUIDE.md`, `r/bazel/rules.bzl`, `r/tests/runner/README.md`, `r/examples/ray_tracer`.

```
game/
  BUILD.bazel
  src/    main.rt | lib.rt (or .rs), modules
  specs/  Lib.antt            (ForTests.antt for tests)
  proofs/ Lib.antt, Invariants.antt, Impls.antt   (only .antt allowed)
  lemmas/                      importable by other crates
```

- Rule name = crate name, an identifier, unique in the whole program. With `std`, don't name crates
  `alloc os access heap global`.
- Rules in one package share `src/specs/proofs`: give each lib and bin its own folder.
- A crate must list `//library/std` even if only a dependency uses it. Default deps include `//library/core`.
- Large example layout: `examples/ray_tracer/{plain,fast,kernel,lanes,lemmas,scenes,optics,demo,tests}`,
  one crate each; `plain` is the oracle for `fast` under the same contract.

Rule attributes (`r/docs/REFERENCE.md` "A rule's attributes", `rules.bzl`): `deps test_deps o3
whole_program profile(need o3) proved unproved unproved_tests axioms logic sliced large proof_megabytes
threads fallback baseline processor const_eval stack_size table_space fuel(dev) foreign_stack cc_deps
rust_deps crate_edition crate_features crate_env debug_assertions uses_core root`.

## 13. External module: exact files

Source: `r/tests/outside` (it only checks `bazel build --nobuild`), `r/.bazelrc`, `r/MODULE.bazel`.

`MODULE.bazel` (outside's uses `path = "../.."`):
```python
bazel_dep(name = "rattle")
local_path_override(module_name = "rattle", path = "../../rattle/rattle")  # from ~/rb/ws/NAME
```
`.bazelversion`: `9.3.1`

`game/BUILD.bazel`:
```python
load("@rattle//bazel:rules.bzl", "rattle_binary", "rattle_library", "rattle_test")

rattle_library(name = "engine", deps = ["@rattle//library/std"])   # put in its own package
rattle_binary(name = "game", o3 = True, whole_program = True,
              deps = ["@rattle//library/std", "//engine"])
rattle_test(name = "engine_test", crate = ":engine")               # beside the library
```
`src/main.rt`: `fn main() {}`.

Needs, **[inferred, untested]**:
- `.bazelrc`: copy from `r/.bazelrc` at least `build --@rules_rust//rust/toolchain/channel=nightly`,
  `--incompatible_strict_action_env`, `--sandbox_default_allow_network=false`.
- Rust toolchain: `r/MODULE.bazel` registers `nightly/2026-08-15` with `dev_dependency = True` and says
  another root picks the compiler itself. Copy its `rust` toolchain extension lines if a build complains.
- The compiler is `build/rattle` inside `r/` (`//:bootstrapped`, made by `./bootstrap.sh`, 4 to 6 hours).
- First build of a new module re-checks library and logic proofs (about 5 min on 12 cores).
- Keep the workspace on the Linux filesystem, not on a Windows drive (`/mnt/..`), for speed.

## 14. Commands

Sources: `r/docs/GUIDE.md`, `r/README.md`, `r/tests/runner/README.md`, `r/compiler/backend/README.md`.
Run from your module root.

| Goal | Command or setting |
|---|---|
| Proved build (the verdict) | `bazel build //game:game` (fails on any open goal; check exit code, `bazel-bin` may be stale) |
| Run | `bazel run //game:game` |
| Fast proof loop | `bazel run //game:game.dev` (rechecks changes, no verdict); `-- --only PREFIX` |
| Test-only dev | `bazel run //pkg:name.tests.dev` |
| Tests | `bazel test //engine:engine_test` |
| Unproved | `proved = False` in the rule (also skips deps' proofs; a verified crate can't depend on it) |
| O3 | `o3 = True`, plus `whole_program = True`; a `name.o3` rule with another name can sit beside |
| Verdict file | `NAME.verdict` is the executable itself; a conditional one adds `NAME.verdict.axioms` |

Unproved without Bazel (`r/README.md`, from `r/`):
```
bazel build --output_groups=code //library/{core,os,access,heap,global,alloc,std}
build/rattle build --unproved --crate-name bank --output build/bank \
    --library-crates core,os,access,heap,global,alloc,std \
    $(for c in core os access heap global alloc std; do echo $c=bazel-bin/library/$c/$c.rti; done) \
    bank=tests/first_programs/bank/src/main.rt,core,std
```
Also `--incremental`, `--watch`. Unproved builds promise nothing, even for safe code, and check no index or
overflow in plain Rattle (`large.md`). O3 may decline a function and say so only in a note: read notes and
disassembly.

## 15. Common errors

Full table: `skills/rattle/references/errors.md`.

| Message | Fix |
|---|---|
| `a value that can't be dropped is lost here` | `#[derive(Drop)]`, `T: Drop`, `Box<dyn S + Drop>`, `impl Fn + Drop + Unconditional`, `Some(_x) => unreachable!()` |
| `mark the function #[unconfined]` | `#[unconfined] #[partial] fn main()` with no clause |
| `loop-i is not a field of record` | label loops; `f = record { zzz = tt }` lists fields |
| `.n projects from a record, but this has type M-Value` | `now.fields_of-self.n` |
| `expected type ℕ, but this has type ℤ` / `Bool` vs `Type` | `<ℤ`, `pos`; `result ≡ true` |
| `... RefValue (List ℕ)` | `xs.now` |
| `an impl's method takes its ghost, requires and ensures clauses from its trait` | put clauses on the trait over a `ghost` member |
| open `assert_eq!` goal in a test under `#![total]` | `#[partial]` on the test |
| `this impl owes PartialEq's laws` | `specs/Impls.antt` + `proofs/Impls.antt`, or `#[derive]` |
| `no proof can be generated yet` | look it up in `proof-terms/README.md`, else write `NAME-by_hand` |

Test notes (`r/tests/runner/README.md`): tests are proved like other code and each runs in its own process;
`#[should_panic(expected=..)]` can't match messages outside unconfined crates.
