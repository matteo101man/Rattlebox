# rb_tasks: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| Scoped parallel work over borrowed data | done | `for_each_chunk`, `par_chunks` | threads started per call |
| Task pool | done | `pool.rt` | long-lived workers; jobs own their data |
| Background tasks | done | `background.rt` | `spawn`, `is_finished`, `take`; one thread per task; no futures |

## What Rattle refused

A long-lived worker cannot be lent borrowed data: `std::thread::spawn_detached` needs `'static`, and a closure that
holds `&mut [u32]` gets "error: a lifetime may not live long enough". Lifting that takes unsafe code, which only
rb_lanes may have. A trait cannot promise that its method does not panic: "a trait's method can't say when it ends
or panics unless it is `final`; say so on each impl's method", so `Pool::run` is marked as possibly panicking.
