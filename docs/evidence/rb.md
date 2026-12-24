# rb: mutation checks

## a sleep longer than a frame (2026-12-23)

Proved: `rest_of_frame` is at most 6900, and fills the frame exactly.
In `engine/rb/src/engine.rt`, `if took < FRAME_US { FRAME_US - took } else { 0 }` became `if took < FRAME_US { FRAME_US - took } else { FRAME_US + 1 }`.
`bash tools/wsl.sh tools/agent_build.sh ecs build --jobs=3 //rb` then fails. The source was restored.

```
error: `engine-rest_of_frame` has goals that its tactic doesn't prove
    goal returns-clause-short, line 311 : ⟦result ≤ 6900⟧ where result = if-took-lt6900.value
    goal returns-clause-fills, line 311 : ⟦took ≤ 6900 → took + result ≡ 6900⟧ where took = args.took, result = if-took-lt6900.value
bazel exit 1
```

## Runs on the GPU (2026-12-23)

`bash tools/run_game.sh hello --frames 150 --capture FILE.ppm` in WSL: exit 0, `D3D12 (NVIDIA GeForce RTX 3090)`,
OpenGL 4.6. The picture is `docs/evidence/hello.png`. The starter game gave `docs/evidence/template.png`.
The keys of the starter game were not tried by hand. `bazel query "somepath(//rb, //rb_gl)"` gave no path.
`tools/test_template.sh` copied the starter project, renamed it and built it: `template: PASS`.
