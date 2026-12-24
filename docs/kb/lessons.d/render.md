# Lessons: render (2026-12-23, all from crates that build with proofs)

- `include_str!` reads only inside the crate's source root, and works as `const X: &str = include_str!(..)`.
  A `&[u8]` const made with `.as_bytes()` fails ("codegen interfaces don't describe core::slice::RefSlice").
- Contracts on `&mut` outputs: `ensures { length out.new ≡ length out.old + 4 }`. A caller of a helper learns
  only what its `ensures` says, so give every writer one, and the totals then prove with no lemma.
- A loop that fills a buffer: the invariant `(length now.data ≡ now.count * 80) × (now.count ≤ 8192)` in
  proofs/Invariants.antt proves the buffer's bound (rb_post).
- Float to int: `use core::num::casts::FloatCast; x.cast()`.
- `ghost` is a keyword in `.rt`, and `data` is one in `.antt` clauses.
- A function that calls `Instant::elapsed` needs `#[unconfined]`; `u64::from(since.elapsed().subsec_nanos())`
  owes no cast goal.
- `safe fn _exit(status: i32) -> !;` is accepted in an extern block.
- A fact about "every record so far": define it in specs by cases on the count,
  `AllFit b i zero = i ≡ i` and `AllFit b i (suc k) = Fits b k i × AllFit b i k` (import `zero, suc` from
  `Prim.Native.Nat`; the numeral `0` is refused as a pattern). Proofs outside the file can't unfold it, so put
  the two step lemmas beside it, each with an `unfolding AllFit` line. The loop invariant is then
  `AllFit .. now.k × (now.k ≤ now.n)`, and only init and preserved need writing.
- Mesa's d3d12 driver (WSLg) is much slower with `glMultiDrawElementsIndirect` than with a loop of
  `glDrawElementsInstancedBaseInstance`; `mesa_glthread=true` helps a call-heavy frame.
- Under WSLg `glXSwapBuffers` sends a frame in several requests and the window can show parts of two frames.
  Draw off screen, `PutImage` into a pixmap, then one `CopyArea`.
- Mesa d3d12: `glReadPixels` into a pixel pack buffer waits for the GPU. A compute shader that writes an SSBO,
  `glCopyNamedBufferSubData` into a `GL_STREAM_READ` buffer and a fence does not. Reading a `GL_DYNAMIC_DRAW`
  buffer with `glGetNamedBufferSubData` took 45 ms for 8 MB; `GL_STREAM_READ` 1.4 ms.
- What the X server has is not what Windows shows: count frame numbers on the screen too
  (`tools/count_windows.ps1`).
