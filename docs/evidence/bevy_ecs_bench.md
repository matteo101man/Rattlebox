# ECS benchmark: Bevy and Rattlebox

The date is 2026-12-23. One computer did all runs. No build ran at the same time.
Each number is the best of 7 runs, in nanoseconds for one entity.

- Rattlebox: `//examples/ecs_bench`, built with proofs, in WSL2 (Ubuntu 24.04). Range of two runs.
- Bevy: `bevy_ecs` 0.20.1, rustc 1.99.0, `release` with fat LTO, one codegen unit and `target-cpu=x86-64-v3`,
  on Windows 10. Range of two runs.

| Work | Bevy, 10,000 | Rattlebox, 10,000 | Bevy, 100,000 | Rattlebox, 100,000 |
|---|---|---|---|---|
| spawn, two components | 72.8 to 75.0 | 26.5 to 27.1 | 71.3 to 75.1 | 31.2 to 32.5 |
| query, one mutable and one shared | 0.9 to 1.0 | 4.0 to 4.1 | 1.8 to 2.0 | 5.2 |
| changed filter, no match | 0.4 | 1.9 | 0.4 | 2.0 to 2.1 |
| one column, no change tick | 0.6 | 0.4 | 0.8 to 0.9 | 0.6 to 0.7 |
| insert a new component | 75.8 to 76.6 | 8.4 to 8.6 | 92.5 to 101.2 | 10.3 to 10.6 |
| insert with commands, replace | 40.2 to 41.4 | 18.4 to 21.1 | 45.6 to 46.1 | 31.2 to 31.4 |
| remove a component | 50.7 to 50.9 | 6.5 to 6.8 | 60.3 to 60.7 | 7.6 to 7.9 |
| despawn | 36.8 to 38.9 | 34.9 to 35.8 | 44.8 to 46.9 | 40.6 to 43.1 |

## Limits

- The operating systems and the memory allocators are different.
- Bevy used its default storage (tables). Its sparse-set storage adds and removes components faster.
- Spawn is one entity at a time. Bevy also has `spawn_batch`, which is faster.
- The Rattlebox program has `o3 = True` in its build rule, as the samurai game has.
- One thread did the work. Bevy can also divide a query between threads.

## The Bevy program

This program is not a part of the engine or of its build. To repeat the run, put it in a new Cargo project.

```rust
use bevy_ecs::prelude::*; use bevy_ecs::world::CommandQueue; use glam::Vec3A; use std::time::Instant; use std::hint::black_box;
#[derive(Component, Clone, Copy)] struct Position(Vec3A);
#[derive(Component, Clone, Copy)] struct Velocity(Vec3A);
#[derive(Component, Clone, Copy)] #[allow(dead_code)] struct Health(u32);
fn t(f: impl FnOnce()) -> u64 { let s = Instant::now(); f(); s.elapsed().as_nanos() as u64 }
fn run(n: u32) -> [u64; 8] {
    let mut w = World::new(); let mut es = Vec::new(); let mut r = [0; 8];
    r[0] = t(|| for _ in 0..n { es.push(w.spawn((Position(Vec3A::ZERO), Velocity(Vec3A::new(1., 2., 3.)))).id()) });
    w.clear_trackers();
    let mut q = w.query::<(&mut Position, &Velocity)>();
    r[1] = t(|| for (mut p, v) in q.iter_mut(&mut w) { p.0 += v.0 });
    w.clear_trackers();
    let mut q = w.query_filtered::<&Position, Changed<Position>>(); let mut seen = 0u32;
    r[2] = t(|| for p in q.iter(&w) { seen += 1; black_box(p); });
    let mut q = w.query::<&mut Position>();
    r[3] = t(|| for mut p in q.iter_mut(&mut w) { p.bypass_change_detection().0 += Vec3A::new(1., 2., 3.) });
    r[4] = t(|| for &e in &es { w.entity_mut(e).insert(Health(100)); });
    r[5] = t(|| { let mut cq = CommandQueue::default(); { let mut c = Commands::new(&mut cq, &w); for &e in &es { c.entity(e).insert(Health(50)); } } cq.apply(&mut w); });
    r[6] = t(|| for &e in &es { w.entity_mut(e).remove::<Health>(); });
    let mut tot = 0u32; for &e in &es { tot = tot.wrapping_add(w.get::<Position>(e).unwrap().0.x.to_bits()); } black_box((tot, seen));
    r[7] = t(|| for &e in &es { w.despawn(e); });
    r
}
fn main() { for n in [10_000u32, 100_000] { let mut b = [u64::MAX; 8]; for _ in 0..7 { let r = run(n); for i in 0..8 { b[i] = b[i].min(r[i]) } }
  for (i, s) in ["spawn","query","changed","column","insert","commands","remove","despawn"].iter().enumerate() { println!("{n} {s} {:.2} ns", b[i] as f64 / n as f64) } } }
```
