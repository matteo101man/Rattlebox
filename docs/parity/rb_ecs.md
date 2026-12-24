# rb_ecs: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| Entity with generation | done | `entity.rt` | proved: a freed handle never resolves; a slot is retired at u32::MAX |
| Archetype/table storage | missing |  | sparse set per component instead |
| Sparse-set storage | done | `sparse.rt`, `index_map.rt` | index map exactness is a type invariant |
| World, component registration | partial | `world.rt` | closed world by macro; no runtime registration |
| Resources | done | `world.rt` | plain fields |
| Spawn, despawn, insert, remove, bundles | done | `world.rt` | tuples up to 6; a bundle inserts one component at a time, so hooks see partial bundles |
| Required components | done | `world!` hook `require: f` | one level per hook; a cycle of requirements would not end |
| Query over several components, shared and mutable | done | `query!` | no nesting over the same column; no QueryData derive |
| With / Without | done | `query!` |  |
| Added / Changed | done | `query!` | u64 ticks, no wrap clamping needed |
| Or filters, Option terms | done | `query!` `or(..)`, `opt_ref`, `opt_mut` | ParamSet missing |
| get, single | done | `sparse.rt` | `single` returns None for zero or many |
| par_iter | done | `par_query!`, `values_mut`, `split_mut` | writes one column, reads any others; threads started per call |
| Commands, FIFO, hook commands run first | done | `commands.rt` |  |
| Custom closure commands | partial | `commands.trigger(event)` | a custom command is an event and its observers; closures cannot be queued, see below |
| Messages with cursors | done | `messages.rt` | proved: a cursor gets each message at most once |
| Component hooks | done | `world.rt` | on_add, on_insert, on_replace, on_remove, on_despawn; several per component |
| Observers | partial | `observe.rt`, `world!` events | global per event type, per entity with propagation (`trigger_at`); lifecycle observers are the hooks, fixed at compile time |
| ChildOf / Children, recursive despawn | done | `hierarchy.rt` | cycles are refused; other relationships missing |
| RemovedComponents | done | `sparse.rt` | `column.removed()` |
| Systems with SystemParam | missing |  | a system is `fn(&mut World)` |

## What Rattle refused

Closure commands, as `Command::Run(Box<dyn FnOnce(&mut World) + Drop>)`:

- with the world type unbounded: "no proof can be generated yet for passing on a bound that may be kept for longer
  than its type is known to live; add a bound like `T: 'static`";
- once in the world's command enum, `insert` and `push` became unprovable in this `#![never_panics]` crate
  (goals `insert-allowed`, `push-allowed`): a boxed closure's call and drop are allowed to panic.

The `world!` macro cannot mark its methods as possibly panicking: "this macro can't write a contract here;
docs/MACROS.md says where one can". So calls through stored function pointers live in library functions.
