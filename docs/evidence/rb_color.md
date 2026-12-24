# rb_color: evidence (2026-12-23)

## Contract

`lut` returns 32 x 32 x 32 RGBA entries.

## Mutation

Applied to a private copy of the workspace only, then undone. rb_color/src/lib.rt: remove `out.push(255);`.

```
$ bazel build //rb_color
exit 1
error: `lut` has goals that its tactic doesn't prove
```

## Tests

`bash tools/wsl.sh tools/agent_build.sh render test //rb_color:rb_color_test`: PASSED. Covers sRGB known values, the ends of the neutral table.


