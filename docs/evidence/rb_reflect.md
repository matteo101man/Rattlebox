# rb_reflect: mutation checks

## set adds an entry (2026-12-23)

Proved: `Fields::set` does not change the number of entries.
In `engine/rb_reflect/src/lib.rt`, `entry.value = value;
                    true` became `entry.value = value;
                    self.entries.push(Entry { path: String::new(), value: Scalar::Bool(true) });
                    true`.
`bash tools/wsl.sh tools/agent_build.sh ecs build --jobs=3 //rb_reflect` then fails. The source was restored.

```
error: `impl-Fields-set` has goals that its tactic doesn't prove
    goal returns-clause-same_count, line 118 : ⟦length self.new.entries ≡ length self.old.entries⟧ where self = args.self
error: `impl-Fields-set` has goals that its tactic doesn't prove
error: `impl-Fields-set` has goals that its tactic doesn't prove
```
