# rb_fuzzy: mutation checks

## a partial match is returned (2026-12-23)

Proved: a match of `places` has one place for each letter of the query.
In `engine/rb_fuzzy/src/lib.rt`, `if out.len() == query.len() { Some(out) } else { None }` became `Some(out)`.
`bash tools/wsl.sh tools/agent_build.sh ecs build --jobs=3 //rb_fuzzy` then fails. The source was restored.

```
error: `places` has goals that its tactic doesn't prove
    goal returns-clause-complete, line 50 : ⟦(p : _) → result ≡ Some p → length p ≡ length query.now⟧ where query = args.query, result = option-Option-make-Some (vec-Vec-Value ℕ alloc-Global-Value) lo
error: `places` has goals that its tactic doesn't prove
bazel exit 1
```
