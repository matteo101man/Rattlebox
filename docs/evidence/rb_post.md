# rb_post: evidence (2026-12-23)

## Contract

`pack` writes 80 bytes a quad; `quad_bytes` never exceeds the quad buffer (655360 bytes).

## Mutation

Applied to a private copy of the workspace only, then undone. rb_post/src/ui.rt: drop the texture word in pack.

```
$ bazel build //rb_post
exit 1
error: `ui-pack` has goals that its tactic doesn't prove
```

## Tests

`bash tools/wsl.sh tools/agent_build.sh render test //rb_post:rb_post_test`: PASSED. Covers quad layout, a missing texture, the quad limit.

The bloom and composite passes have no test beyond the pictures.
