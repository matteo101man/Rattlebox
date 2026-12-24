# rb_render: evidence (2026-12-23)

## Contract

`UiList::push` adds one quad; `graph::plan` answers for every pass.

## Mutation

Applied to a private copy of the workspace only, then undone. rb_render/src/ui.rt: push the quad twice.

```
$ bazel build //rb_render
exit 1
error: `ui-impl-UiList-push` has goals that its tactic doesn't prove
```

## Tests

`bash tools/wsl.sh tools/agent_build.sh render test //rb_render:rb_render_test`: PASSED. Covers culling, sorting, the render graph.


