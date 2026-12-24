# rb_transform: mutation checks

Date: 2026-12-23. Each body below was broken on purpose and `bash tools/wsl.sh tools/agent_build.sh ecs build //rb_transform` was run.
The source was restored afterwards.

## What is proved

Memory safety, and `push_all` stacks exactly one entry per child, each with the parent's finished global. Parent-first
composition, `look_to` and rotations are tested, not proved. The crate is `#![never_panics]`.

## a child is stacked twice

`engine/rb_transform/src/propagate.rt`: `stack.push((child, global));` became `stack.push((child, global));
        stack.push((child, global));`. Build exit code 1.

```
error: `propagate-push_all` has goals that its tactic doesn't prove
    goal loop-child-preserved, line 88 : propagate-push_all.loop-child { this-call = this-call; args = args; list = args.list; global = args.global; stack = { old = borrow-push-2.new; new = args.stack.new; }; child-itera
error: `propagate-push_all` has goals that its tactic doesn't prove
error: `propagate-push_all` has goals that its tactic doesn't prove
```

## Round 2 (2026-12-23)

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_transform:rb_transform_test`: passed, with proofs on. The features added in this round have known-answer tests in `src/tests.rt`; they add no new functional contract.
