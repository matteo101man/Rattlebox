# rb_bounds: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_bounds:rb_bounds_test`: passed, with proofs on.

## Mutation check

In `engine/rb_bounds/src/lib.rt`: from_points returns None for points. `... ecs build //rb_bounds:rb_bounds` then fails with

```
error: `impl-Aabb-from_points` has goals that its tactic doesn't prove
goal returns-clause-found, line 77 : ⟦0 < length points.now → result ≢ None⟧ where points = args.points, result = option-Option-make-None Aabb-Value
```

The source was restored after the run.
