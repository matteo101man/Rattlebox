# rb_curve: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_curve:rb_curve_test`: passed, with proofs on.

## Mutation check

In `engine/rb_curve/src/spline.rt`: locate past the end returns count. `... ecs build //rb_curve:rb_curve` then fails with

```
error: `spline-locate` has goals that its tactic doesn't prove
goal returns-clause-inside, line 80 : ⟦0 < count → result < count⟧ where count = args.count, result = if-count-eq0.value
```

The source was restored after the run.
