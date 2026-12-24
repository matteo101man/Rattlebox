# rb_pbr: evidence (2026-12-23)

## Contract

The vertex writers add the bytes of the host's formats (56 static, 24 more skinned); `CubeState::now_drawn` records the version and marks every face.

## Mutation

Applied to a private copy of the workspace only, then undone. rb_pbr/src/assets.rt: drop the fourth joint in put_skin.

```
$ bazel build //rb_pbr
exit 1
error: `assets-put_skin` has goals that its tactic doesn't prove
```

## Tests

`bash tools/wsl.sh tools/agent_build.sh render test //rb_pbr:rb_pbr_test`: PASSED. Covers joined meshes rebase indices and have the right vertex size, the shadow cache, a masked material.

The frame encoder and the shaders have no test; they were checked by looking at 14 captures.

## Render scale bounds (2026-12-23)

`next_scale` ensures `50 <= result <= 100`. `bazel build //rb_pbr` with `if now >= 60 { now - 10 } else { 50 }`
replaced by `now - 10` is refused: `next_scale has goals that its tactic doesn't prove`.
