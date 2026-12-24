# rb_dev: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_dev:rb_dev_test`: passed, with proofs on.

## Mutation check

In `engine/rb_dev/src/lib.rt`: bar one above the height. `... ecs build //rb_dev:rb_dev` then fails with

```
error: `bar` has goals that its tactic doesn't prove
goal returns-clause-fits, line 15 : ⟦result ≤ height⟧ where height = args.height, result = if-scaled-height.value
```

The source was restored after the run.
