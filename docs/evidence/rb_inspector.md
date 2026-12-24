# rb_inspector: mutation checks

## the cursor leaves the list (2026-12-23)

Proved: `step_cursor` stays below the count.
In `engine/rb_inspector/src/lib.rt`, `if next < count { next } else { 0 }` became `next`.
`bash tools/wsl.sh tools/agent_build.sh ecs build --jobs=3 //rb_inspector` then fails. The source was restored.

```
error: `step_cursor` has goals that its tactic doesn't prove
    goal returns-clause-inside, line 60 : ⟦0 < count → result < count⟧ where count = args.count, result = if-forward.next
error: `step_cursor` has goals that its tactic doesn't prove
bazel exit 1
```
