# rb_settings: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_settings:rb_settings_test`: passed, with proofs on.

## Mutation check

In `engine/rb_settings/src/lib.rt`: clamp_to keeps a value above high. `... ecs build //rb_settings:rb_settings` then fails with

```
error: `clamp_to` has goals that its tactic doesn't prove
goal returns-clause-inside, line 30 : ⟦low ≤ high → low ≤ result × result ≤ high⟧ where low = args.low, high = args.high, result = if-value-low.value
```

The source was restored after the run.
