# rb_noise: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_noise:rb_noise_test`: passed, with proofs on.

## Mutation check

In `engine/rb_noise/src/lib.rt`: wrap modulo 257. `... ecs build //rb_noise:rb_noise` then fails with

```
error: `wrap` has goals that its tactic doesn't prove
goal returns-clause-inside, line 14 : ⟦result < 256⟧ where result = cast_unsigned.result % 257
```

The source was restored after the run.
