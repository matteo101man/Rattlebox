# rb_mesh: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_mesh:rb_mesh_test`: passed, with proofs on.

## Mutation check

In `engine/rb_mesh/src/builder.rt`: triangle skips the check of c. `... ecs build //rb_mesh:rb_mesh` then fails with

```
error: `builder-impl-Builder-triangle` has goals that its tactic doesn't prove
goal returns-clause-whole, line 61 : ⟦(result ≡ true → self.new.indices ≡ self.old.indices ++ [ a, b, c ] × a < length self.old.vertices × b < length self.old.v
```

The source was restored after the run.
