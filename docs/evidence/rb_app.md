# rb_app: mutation checks

Date: 2026-12-23. Each body below was broken on purpose and `bash tools/wsl.sh tools/agent_build.sh ecs build //rb_app` was run.
The source was restored afterwards.

## What is proved

`clamp_delta` is at most 250 ms and leaves shorter frames alone; `Timer::tick` keeps `elapsed <= duration`; a fixed step
lowers the overstep; a stopwatch never goes back. Ordering, stages, states and determinism are tested, not proved.

## the 250 ms clamp is removed

`engine/rb_app/src/time.rt`: `if real_ns > MAX_DELTA_NS { MAX_DELTA_NS } else { real_ns }` became `real_ns`. Build exit code 1.

```
error: `time-clamp_delta` has goals that its tactic doesn't prove
    goal returns-clause-bounded, line 117 : ⟦result ≤ 250000000⟧ where result = args.real_ns
error: `time-clamp_delta` has goals that its tactic doesn't prove
    goal returns-clause-bounded, line 117 : ⟦result ≤ 250000000⟧ where result = args.real_ns
bazel exit 1
```

## a one-shot timer runs past its duration

`engine/rb_app/src/timer.rt`: `self.elapsed_ns = self.duration_ns;
        }
    }

    pub fn finished` became `self.elapsed_ns = total;
        }
    }

    pub fn finished`. Build exit code 1.

```
error: `timer-impl-Timer-tick` has goals that its tactic doesn't prove
    goal returns-clause-within, line 57 : ⟦self.new.elapsed_ns ≤ self.new.duration_ns⟧ where self = args.self
error: `timer-impl-Timer-tick` has goals that its tactic doesn't prove
error: `timer-impl-Timer-tick` has goals that its tactic doesn't prove
```

## Round 2 (2026-12-23)

`bash tools/wsl.sh tools/agent_build.sh ecs test //rb_app:rb_app_test`: passed, with proofs on. The features added in this round have known-answer tests in `src/tests.rt`; they add no new functional contract.
