# rb_app: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| App, Plugin | done | `app.rt` | no PluginGroup, ready/finish/cleanup |
| Main schedules | done | `Stage` | no PreStartup/PostStartup/FixedFirst.. sub-stages; added Render |
| before / after / run_if | done | `app.rt` | several labels per system (sets), `set_before`, `set_run_if`, `chain`; labels are numbers |
| Ambiguity detection | partial | `App::ambiguities` | only over data a system declares with `reads`/`writes` |
| Parallel executor | missing |  | single threaded, insertion order breaks ties |
| Automatic apply_deferred | partial | `app.rt` | applies after every system |
| FixedUpdate with accumulator and clamp | done | `time.rt` | 60 Hz (Bevy default is 64 Hz) |
| Time real / virtual / fixed, pause, speed | done | `time.rt` | speed in thousandths |
| Timer, Stopwatch | done | `timer.rt` |  |
| States, OnEnter/OnExit/OnTransition | done | `state.rt` | `State`, `SubState`, `Computed`; no state-scoped despawn |
| Frame diagnostics and log | done | `diagnostics.rt`, `Diagnostics` | series store and bounded log; no plugin that fills them |
| Headless deterministic run, state hash | done | `app.rt` | no Bevy counterpart |
