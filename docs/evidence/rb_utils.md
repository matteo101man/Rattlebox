# rb_utils: mutation checks

## a bit outside the filter (2026-12-23)

Proved: `bit_of` is below the number of bits.
In `engine/rb_utils/src/lib.rt`, `if bits == 0 { 0 } else { x % bits }` became `if bits == 0 { 0 } else { x % bits + 1 }`.
`bash tools/wsl.sh tools/agent_build.sh ecs build --jobs=3 //rb_utils` then fails. The source was restored.

```
error: `bit_of` has goals that its tactic doesn't prove
    goal returns-clause-inside, line 101 : ⟦0 < bits → result < bits⟧ where bits = args.bits, result = if-bits-eq0.value
error: `bit_of` has goals that its tactic doesn't prove
bazel exit 1
```
