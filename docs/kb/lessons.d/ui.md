# Lessons from the UI, audio and input author

Each snippet is from code that compiled on 2026-12-23.

## Contracts on slices and vectors

A slice parameter is a reference in a spec: write `hits.now`. A vector behind `&mut self` is `self.old.lines`.

```rust
pub fn closest(hits: &[Option<f32>]) -> Option<usize>
    ensures inside { (d : ℕ) → result ≡ Some d → d < length hits.now }

pub fn line(&mut self, a: Vec3, b: Vec3, color: [u8; 4])
    ensures kept { length self.old.lines < 65536 → length self.new.lines ≡ length self.old.lines + 1 }
```

## `never_panics` for part of a crate

`#![never_panics]` can't head a module file, and `#[never_panics]` can't go on a `mod` line. Put it on the
functions, or on the whole crate.

```rust
#[never_panics]
pub fn share(free: u32, weight: u32, total: u32) -> u32
    ensures { result ≤ free }
```

## Floats without proof goals

Operators on `f32` owe NotNan goals; `core::num::MaybeNan<f32>` does not.

```rust
pub type Real = MaybeNan<f32>;

#[inline(always)]
#[never_panics]
pub fn plain(x: Real) -> f32 {
    f32::from_bits(x.to_bits())
}
```

`n as f32` for an integer owes a goal unless its range is known to fit 24 bits (mask it, or compare first).
`core::num::casts::FloatCast::cast` converts float to integer only.

## A helper with a range clause saves goals downstream

```rust
fn byte_of(x: Real) -> u32
    ensures { result ≤ 255 }
```

## Names

A parameter called `length` hides the prelude's `length` in the function's contracts. A struct with a
lifetime needs `#[derive(Drop)]`.

## Threads

```rust
let queue: Arc<Mutex<Vec<Command>>> = Arc::new(Mutex::new(Vec::new()));
let mut guard = queue.lock();   // never panics
```

## Tools

Windows Python defaults to the local code page: set `PYTHONUTF8=1` before editing sources with it, or a
script can fail halfway and leave the file unchanged.

## Signed bounds and "differs" in contracts (2026-12-23)

`≠` and `∧` are not in scope in `ensures`, and a numeral has no sign. These compile:

```
ensures fresh { 1 < n → ¬ (result ≡ last) }
```

For two bounds write two `ensures` clauses. For a bound on a signed result, prove it on an unsigned magnitude helper
and apply the sign outside.
