# rb_random: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_random:rb_random_test`: passed, with proofs on.

## Mutation check

In `engine/rb_random/src/lib.rt`: below returns any u32. `... ecs build //rb_random:rb_random` then fails with

```
error: `impl-Rng-below` has goals that its tactic doesn't prove
goal returns-clause-inside, line 37 : ⟦0 < n → result < n⟧ where n = args.n, result = next_u64.result / (2 ^ 32)
```

The source was restored after the run.
