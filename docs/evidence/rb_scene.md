# rb_scene: evidence (2026-12-23)

## Tests

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_scene:rb_scene_test`: passed, with proofs on.

## Mutation check

In `engine/rb_scene/src/lib.rt`: a node may be its own parent. `... ecs build //rb_scene:rb_scene` then fails with

```
error: `parent_ok` has goals that its tactic doesn't prove
goal returns-clause-earlier, line 39 : ⟦result ≡ true → parent < index⟧ where parent = args.parent, index = args.index, result = leb args.parent args.index
```

The source was restored after the run.

## a refused entity is added (2026-12-23)

Proved: when `add_entity` returns `None`, the number of entities does not change.
In `engine/rb_scene/src/lib.rt`, `if let Some(from) = from {
            if (from as usize) >= self.prefabs.len() {
                return None;` became `if let Some(from) = from {
            if (from as usize) >= self.prefabs.len() {
                self.entities.push(Item { name: String::new(), parent: None, from: None, changes: Vec::new() });
                return None;`.
`bash tools/wsl.sh tools/agent_build.sh ecs build --jobs=3 //rb_scene` then fails. The source was restored.

```
error: `impl-Document-add_entity` has goals that its tactic doesn't prove
    goal returns-then-from-len-clause-refused, line 205 : ⟦result ≡ None → length self.new.entities ≡ length self.old.entities⟧ where self = args.self, result = option-Option-make-None ℕ
error: `impl-Document-add_entity` has goals that its tactic doesn't prove
bazel exit 1
```
