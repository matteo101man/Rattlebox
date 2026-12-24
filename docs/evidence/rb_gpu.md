# rb_gpu: evidence (2026-12-23)

## Contract

An accepted command names only live resources of the right kind, and indexed draws stay inside their mesh (`specs/Live.antt`, `Resources::accept`); each encoder adds exactly its stated number of bytes. The per-record range check of `DrawList` is run and tested but is not stated in a theorem.

## Mutation

Applied to a private copy of the workspace only, then undone. rb_gpu/src/validate.rt, draw_fits: `greatest < vertices` -> `greatest <= vertices`.

```
$ bazel build //rb_gpu
exit 1
error: `validate-draw_fits` has goals that its tactic doesn't prove
```

## Tests

`bash tools/wsl.sh tools/agent_build.sh render test //rb_gpu:rb_gpu_test`: PASSED. Covers mesh index range, draw and list refusal, destroy, buffer ranges, textures, targets, passes, reply decoding.

`rb_gl` and `rb_gpu_host` have no tests; the host's verdict rests on the axioms listed in `rb_gpu_host.verdict.axioms` (87 with the presenter).

## The draw-list range check (2026-12-23)

Contract: `validate::Resources::check_list` ensures that an accepted `DrawList` names a live pipeline and
`specs.ListHolds` for the mesh: the list is whole 16-byte records, and each record's count and first index
(little-endian words at 0 and 8) stay inside the mesh's indices, whose greatest value is below its vertex
count. `accept`'s `ensures list` states it for the command. Proofs: `proofs/Lib.antt` (two loop goals),
`specs/Live.antt` (`AllFit`). `rb_gpu` does not check `base_instance`; the host's shaders read the instance
buffer at it, which OpenGL leaves to the program.

Command: `bazel build //rb_gpu` in a private copy with one change each; all refused (exit 1).

| Change to `src/validate.rt` | Refused at |
|---|---|
| `(first as u64) + (count as u64) <= indices as u64` -> `count <= indices` | `validate-record_fits` |
| `while k < n` -> `while k + 1 < n` | `validate-impl-Resources-check_list` |
| `record_fits(records, k, ..)` -> `record_fits(records, 0, ..)` | the loop proof: `loop-k.k` against `0` |

Build and tests, 2026-12-23 (workspace render): //rb_gpu //rb_gl //rb_render //rb_color //rb_post //rb_pbr //rb_gpu_host //pilot_gpu
//examples/house_viewer //examples/ui_gallery //rb_ui //examples/samurai_duel built; the five rb_* tests passed;
tools/audit.sh: ok; pilot_gpu with the host: 881 frames, 293 fps, both exit 0.

## GLX in place of EGL, and the window test (2026-12-23)

`tools/test_visible.sh` (X11 read of the host's window, mean brightness), workspace render: pilot_gpu 31.5,
hello 84.3, blocks 37.1, house_viewer 68.9, samurai_duel 45.6, all ok; `tools/capture_window.ps1` pictures of the
five on the Windows side were looked at. The same test on the EGL build fails: "x11 shm".

`Present(vsync)` ensures `v <= 1` and `Texture` ensures `flags < 16` when accepted. `if vsync <= 1` -> `<= 2` and
`if t.flags >= 16` -> `> 16` are both refused by `bazel build //rb_gpu`.

## Own presentation (2026-12-23)

`tools/test_visible.sh` now runs the host with `--counter` and `tools/check_display.py` reads the three counters
from the window for 3 s. All five programs passed (no torn read; 52 to 61 new frames a second). With the pixmap
left out (bands sent straight into the window) it fails: house_viewer 314 torn reads of 752, pilot_gpu 95 of
985. Build of the renderer's targets and examples, the tests of rb_color, rb_gpu, rb_pbr, rb_platform, rb_post,
rb_render, and tools/audit.sh passed.
