# rb_tasks: mutation checks

Date: 2026-12-23. Each body below was broken on purpose and `bash tools/wsl.sh tools/agent_build.sh ecs build //rb_tasks` was run.
The source was restored afterwards.

## What is proved

`chunk_len` is positive and `result * workers >= len`. That chunks are disjoint comes from `split_at_mut`; that each item
is visited once is tested, not proved.

## chunk_len rounds down (the last items would get an extra chunk)

`engine/rb_tasks/src/lib.rt`: `whole + 1` became `whole`. Build exit code 1.

```
error: `chunk_len` has goals that its tactic doesn't prove
    goal returns-clause-positive, line 24 : ⟦0 < result⟧ where result = if-len-eq0-2.value
    goal returns-clause-covers, line 24 : ⟦0 < workers → len ≤ result * workers⟧ where len = args.len, workers = args.workers, result = if-len-eq0-2.value
error: `chunk_len` has goals that its tactic doesn't prove
bazel exit 1
```

## Pool (2026-12-23)

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_tasks:rb_tasks_test`: passed (the crate now has
`#![never_panics]`). `... ecs run //examples/ecs_bench`, load average about 22 on 20 threads:

| jobs | empty call, mean | empty call, best | 100k items x 64 adds | scoped threads, empty call |
|---|---|---|---|---|
| 2 | 1.1 us | 0.2 us | 1788 us | 74 us |
| 4 | 1.4 us | 0.2 us | 1713 us | 110 us |
| 8 | 3.4 us | 0.4 us | 905 us | 203 us |
| 16 | 39 us | 0.6 us | 692 us | 423 us |

An empty call is short mostly because the caller takes the jobs itself before a worker has woken.
