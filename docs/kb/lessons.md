# Lessons from the pilot (read this before writing engine code)

Compiler: commit 3237c14 (`~/rb/rattle/rattle/build/rattle`). Keep this commit for all builds.
Every snippet here is from a file in `engine/` that built with its proofs on 2026-12-23. Where this file and
the other kb files disagree, this file is right. Items marked **not tried** are not evidence.

## 1. Commands

`AGENTS.md` section 4 has the commands.

- Edit in the repository. `tools/agent_build.sh NAME` copies `engine/` to `~/rb/ws/NAME` and builds there.
  Do not edit that copy: the next build overwrites it.
- `wsl.exe` reads the input of the calling shell: without `</dev/null` the commands after it can vanish.
- From Git Bash, `wsl.exe` needs `MSYS_NO_PATHCONV=1` for Linux paths (`tools/wsl.sh` sets it).
- All workspaces share the disk cache `~/.cache/rattlebox-disk`, so library proofs are checked one time.

## 2. Build times (i7-class 20 threads, 31 GB)

| Build | Time |
|---|---|
| first build of the module: core, alloc, std proofs and four small crates, with another Rattle build running | 406 s |
| one edited library (`rb_gpu`, ~350 lines), proofs included | 4 to 11 s |
| the three binaries after their libraries | about 10 s |

Proof time is not the problem. Get a proved build from the start; no `*.fast` target was needed.

## 3. Bazel setup that works

`engine/MODULE.bazel`: `local_path_override` of `rattle` to `../../rattle/rattle` (from a build workspace), `bazel_dep` on
`rules_cc` 0.2.18 and `rules_rust` 0.74.0, the `rust.toolchain(..)` block copied from Rattle's own
`MODULE.bazel`, then `register_toolchains("@rust_toolchains//:all")`. `.bazelversion` 9.3.1.

One package per crate: `NAME/{BUILD.bazel,src/,specs/,proofs/}`, rule name = directory name.

```python
load("@rattle//bazel:rules.bzl", "rattle_library", "rattle_test")

rattle_library(name = "rb_math", deps = ["//rb_lanes"])          # add "@rattle//library/std" for Vec etc.
rattle_test(name = "rb_math_test", size = "small", crate = ":rb_math")
```

```python
rattle_binary(name = "pilot_window", o3 = True, whole_program = True,
              processor = "x86-64-v3",                              # on the binary only is enough
              deps = ["//rb_platform", "@rattle//library/std"])
```

- `bazel-bin/NAME/NAME.verdict` **is the executable itself** (same sha256), not a text report. A conditional
  verdict also writes `NAME.verdict.axioms` (text). No such file and no `--axiom` argument = full verdict.
- A build that fails leaves the old binary in `bazel-bin`. Check the exit code.

## 4. Proof idioms that closed by `auto` with nothing written

- `wrapping_*`, `saturating_*`, `checked_*` arithmetic: no goals. Loops built from them need no invariant.
- Casts after a mask: `((x & 0xffff) as u32)`. Put the mask inside: `as` binds tighter than `&`.
- Index under a test of the length:
  ```rattle
  let at = id as usize;
  let slots = self.slots.as_slice();
  if at < slots.len() { slots[at] } else { Slot::Empty }
  ```
- Otherwise `get`/`get_mut` with `match`, also with ranges: `bytes.get(HEAD..end)`, `out.get_mut(at..)`.
- Literal indices into fixed arrays (`a[0]`, `face[8]` of `[f32; 9]`) and `b[k & 3]`.
- `?` on `io::Result` and on `Result<_, MyError>`; `if let` inside loops; constants as `match` patterns;
  `const` tables of floats; `macro_rules!` that emits SIMD functions; `#[derive(Drop)]` on a struct that holds
  a `UnixStream`; dropping an `io::Error` in `Err(_)`.
- `Vec::push` under `#![never_panics]`.
- Length contracts over chains of calls, with this once per crate (`rb_gpu/proofs/Lib.antt`):
  ```antt
  from RattleGenerated.Prelude use ThisTarget
  mod proofs ⦃this_target : ThisTarget⦄ where

  from Rattle.core.specs.Lemmas.Auto use auto
  from native.List use length-append

  pub ruleset default_tactic = (auto, length-append)
  ```
  A crate with no lemmas has only:
  ```antt
  mod proofs {𝓁} where
  pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
  ```
  and a `specs/Lib.antt` that is one comment line.

## 5. Patterns to copy

### A loop with an invariant (`rb_gpu`)

```rattle
pub fn put_bytes(out: &mut Vec<u8>, s: &[u8])
    ensures { length out.new ≡ length out.old + length s.now }
{
    for &b in s {
        out.push(b);
    }
}
```
`proofs/Invariants.antt` (name = `module-function`, field = `loop-` + loop variable):
```antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where

from Rattle.rb_gpu.crate.given use encode-put_bytes-given
from RattleGenerated.Prelude use length, ◌+◌, ◌≡◌

abbrev pub encode-put_bytes {𝓁} : encode-put_bytes-given {𝓁, _}
encode-put_bytes = record {
  loop-b = λ now. length now.out.old + length now.b-iterator ≡ length now.args.out.old + length now.s.now;
}
```

### A property over an enum table (`rb_gpu`, "an accepted draw names only live resources")

`specs/Lib.antt`: `pub mod Live` and `pub from Live use *`. Both lines are needed. `specs/Live.antt`:
```antt
from Prim.Native.Nat use ℕ, ◌<◌, ◌≤◌
from Rattle.rb_gpu.types use validate-Slot
from native.List use get_elem?
from std.List use List
from std.Option use some
from std.Path use ◌≡◌

abbrev pub DrawsLive : List validate-Slot → (shader vertices indices texture count : ℕ) → Type 0
DrawsLive slots shader vertices indices texture count =
    (get_elem? slots shader ≡ some validate-Slot.Shader)
    × (get_elem? slots texture ≡ some validate-Slot.Texture)
    × ((vertex_count index_count greatest : ℕ)
        × (get_elem? slots vertices ≡ some (validate-Slot.Vertices vertex_count))
        × (get_elem? slots indices ≡ some (validate-Slot.Indices index_count greatest))
        × (count ≤ index_count) × (greatest < vertex_count))
```
Clauses (`src/validate.rt`):
```rattle
ghost { from native.List use get_elem? };

pub fn slot(&self, id: u32) -> Slot
    ensures at { (result ≡ types.validate-Slot.Empty) ⊎ (get_elem? self.now.slots id ≡ Some result) }

fn check_draw(&self, d: Draw<'_>) -> Result<(), Refusal>
    ensures live { result ≡ Ok tt → specs.DrawsLive self.now.slots d.shader d.vertices d.indices d.texture d.count }

pub fn accept(&mut self, command: Command<'_>) -> Result<(), Refusal>
    ensures live {
        (d : _) → command ≡ types.command-Command.Draw d → result ≡ Ok tt
            → specs.DrawsLive self.old.slots d.shader d.vertices d.indices d.texture d.count
    }
```
Once `slot` had its `ensures`, `auto` closed the rest. **A caller learns nothing about a helper that has no
`ensures`**: an open goal that lists `x = { result : T; }` with no fact means "give `x`'s function a contract".
A struct with no `Model` shows its fields in clauses: `self.now.slots`. Enum types and variants: module path
with dashes, `types.validate-Slot.Empty` in `.rt`, `validate-Slot.Empty` after importing the type in `.antt`.

### Decoder that cannot panic

`#![never_panics]` at the crate root (and `#[never_panics]` on `decode`, to say it where it is read). Read with
`get`, add with `saturating_add`, return `Result`. No proof was written for it. It claims: no panic on any
input. It does not claim: that decode inverts encode (only a test checks one case).

### Contract on a small predicate

```rattle
pub fn draw_fits(count: u32, indices: u32, greatest: u32, vertices: u32) -> bool
    ensures { result ≡ true → (count ≤ indices) × (greatest < vertices) }
{
    if count <= indices { greatest < vertices } else { false }
}
```
Breaking the body to `count <= indices` is refused with a counterexample (`docs/evidence/mutation_refused.txt`).
Do this check for every contract that matters.

### SIMD load with its bound (`rb_lanes`)

```rattle
#[inline(always)]
#[never_panics]
pub fn load_f32x8(list: &[f32], start: usize) -> f32x8
    requires { start + 8 ≤ length list.now }
    ensures { result ≡ take 8 (drop start list.now) }
{
    f32x8::from_slice(list.split_at(start).1)
}
```

## 6. Errors met, and the fix

| Message | Cause | Fix |
|---|---|---|
| ``expected `MaybeNan<f32>`, found `MaybeNan<f64>` `` + ``expected `f64`, found `f32` `` | `MaybeNan::new(x)` picks the `f64` impl even where `f32` is expected | `MaybeNan::<f32>::new(x)` |
| `this is applied to an argument but has type ℕ` on a `length ..` clause | a parameter or local named `length` hides the prelude's | rename it |
| ``assert!abort-else-..-allowed`` in a `#[test]`, goal `..panics_only_if` | the crate is `#![never_panics]`. `#[partial]` does **not** help | `fn t()` `panics_only_if { ⊤ }` `{` |
| `module 'Live': not found` / `no 'mod' line names this file` | `specs/Lib.antt` needs `pub mod Live` before `pub from Live use *` | both lines |
| `returns-clause-X` open, and a callee shows `result` with no `ensures` | callee without contract | add `ensures` to the callee |

## 7. Numbers and SIMD

- Operators on bare `f32` owe a no-NaN goal. Do arithmetic in `f32x4`/`f32x8` or `MaybeNan<f32>`
  (`rb_lanes::Real`, `real(x)`, `plain(r)`). `f32` comparisons, `sqrt`, `acos`, `to_bits`, `from_bits` and
  `reduce_sum` owe nothing, so `if squared > 0.0 { v / f32x4::splat(squared.sqrt()) }` needs no proof.
- `plain(r)` is `f32::from_bits(r.to_bits())`.
- `use core::simd::StdFloat;` for `round`/`floor`; `core::simd::prelude::*` has the rest. `Simd::swizzle` with
  literal indices, `Mask | Mask`, `mask.select(a, b)`, negative literals and `-vector` all work.
- Avoid casts between float and integer lanes (slow, lane by lane): `rb_math/src/trig.rt` finds the quadrant in
  floats. Its known answers pass at 1e-4 up to angle 100.
- `u32x8::to_le_bytes()` (trait `core::simd::ToBytes`) turns pixels into bytes.

## 8. FFI (only `rb_gl`, only `rb_gpu_host`)

```python
cc_library(name = "glx_gl", linkopts = ["-lGLX", "-lX11", "-lOpenGL"])  # packages libopengl-dev, libx11-dev
rattle_library(name = "rb_gl", cc_deps = [":egl_gl"], visibility = ["//rb_gpu_host:__pkg__"], deps = [..])
rattle_binary(name = "rb_gpu_host", axioms = ["rb_gl"], cc_deps = [], foreign_stack = 4194304, ..)
```
Signatures that pass the verdict and work (`unsafe extern "C" { pub(crate) safe fn .. }`, no clauses):

| C | Rattle |
|---|---|
| opaque handle (`EGLDisplay`, `EGLSurface`..), `EGLNativeWindowType`, `GLsizeiptr`, offset-as-pointer | `usize` |
| `EGLBoolean`, `GLenum`, `GLuint` / `GLint`, `GLsizei` / `GLboolean` | `u32` / `i32` / `u8` |
| `T *out` of one value | `&mut T` |
| `const void *` that is only read | `*const u8` from `slice.as_ptr()` |
| `const char *const *`, `const GLint *` | `&*const u8`, `&i32` |
| `void *pixels` that C writes, last parameter | `&mut [u8]` (C ignores the extra length) |
| returned `const char *` | `*const u8`, handed to `puts`; then `fflush(0)` |

- Every one of these is an axiom. The raw-pointer ones say "touches nothing", which the wrappers, not the logic,
  keep harmless: they compare the slice's length with what C will read. A `requires*` clause would say it in
  the logic (**not tried**).
- **End the host with `_exit`** (`Context::close`: flush, then `_exit`). Returning from `main`, or tearing the
  context down after the client's window is gone, crashed in Mesa's D3D12 driver.

## 9. Runtime facts

- GL: `D3D12 (NVIDIA GeForce RTX 3090)`, `4.6 (Core Profile) Mesa 25.2.8`. GLVND exports the core functions;
  GLX draws in a window that another process made. Environment: `LD_LIBRARY_PATH=/usr/lib/wsl/lib
  GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA`.
- **EGL shows nothing under WSLg.** It presents through MIT-SHM, the attach fails on every frame ("Failed to
  attach to x11 shm"), and the window is black, although `glReadPixels` still returns the frame. Never filter
  that message, and test what the window shows (`tools/test_visible.sh`). Every frame rate measured through
  EGL was a rate of frames that were not displayed.
- `glClipControl(GL_LOWER_LEFT, GL_ZERO_TO_ONE)` goes with `Mat4::perspective_rh`.
- Frame rates swing with machine load by a factor of two or more. Quote a range and the load.

The `pilot_gpu` rows below were taken through EGL and are **not displayed rates** (see above).

| Program (swap interval 0, no vsync) | fps over 10 s runs |
|---|---|
| `pilot_window`, 1280x720 `PutImage` | 188 to 250 (158 while a compiler build ran) |
| `pilot_gpu`, 1280x720, one cube | 235 to 690 |
| `pilot_gpu`, 1920x1080, one cube | 290 to 435 |

These count frames that the program finished, not frames that reached the screen.

## 10. Not tried

Threads and locks, `dyn`, generics with ghost members, `requires*`, a window resize, mouse events, culling,
mipmaps, many draws a frame, large uploads, audio. Write a small spike before building on any of them.

Still open from the pilot:
- The FFI imports could state what they read with `requires*`.
- The host ends on the first bad command (see `docs/guide/rendering.md` for the current protocol).
- `decode` is proved free of panics. It is not proved to be the inverse of `encode`.
