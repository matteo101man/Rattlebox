# Writing a game with rb_ecs

This guide shows the entity component system, the app loop, transforms and parallel work.
The other new crates are in `docs/guide/crates.md`.

Each Rattle block comes from `engine/examples/guide/src/`. A test builds that code with its proofs and runs it.
Run the test with this command:

    bash tools/wsl.sh tools/agent_build.sh YOU test --jobs=3 //examples/guide:guide_test </dev/null

Run this command to copy changed code into the guides:

    python tools/doc_snippets.py

A complete headless program is in `engine/examples/bouncing`.

Add these dependencies: `//rb_ecs`, `//rb_app`, `//rb_transform`, `//rb_tasks`, `//rb_math`, `@rattle//library/std`.

<!-- snippet: imports -->
```rattle
use rb_app::{App, Label, Plugin, Stage, State, StateValue, Time, Timer, Transition, system, timed_world};
use rb_ecs::{AppWorld, Cursor, Entity, Hasher, StateHash, query, world};
use rb_math::Vec3;
use rb_tasks::par_chunks;
use rb_transform::{GlobalTransform, Transform, propagate};
```

## 1. Components, messages and events

A component, resource, message or event is your own type. The type must derive `Drop`.
Each component type has one column. Put two equal data types in two different structs.

<!-- snippet: components -->
```rattle
#[derive(Clone, Copy, Drop)]
pub struct Velocity(pub Vec3);

#[derive(Clone, Copy, Drop)]
pub struct Health(pub u32);

/// A tag component: no data.
#[derive(Clone, Copy, Drop)]
pub struct Enemy;

/// A message: written by one system, read by others later.
#[derive(Clone, Copy, Drop)]
pub struct Damage {
    pub target: Entity,
    pub amount: u32,
}

/// An event: its observers run at once.
#[derive(Clone, Copy, Drop)]
pub struct Died(pub Entity);
```

## 2. The world

Bevy finds component types while the program runs. Rattlebox does not.
You list the types one time, and the `world!` macro writes the `World` type.

<!-- snippet: world -->
```rattle
world! {
    pub struct World {
        components {
            transform: Transform,
            global: GlobalTransform,
            velocity: Velocity,
            health: Health,
            enemy: Enemy [on_add: enemy_added, on_remove: enemy_removed],
        }
        resources {
            time: Time,
            screen: State<Screen>,
            damage_read: Cursor,
            enemies_alive: u32,
            kills: u32,
            spawn_timer: Timer,
        }
        messages { damage: Damage, }
        events { Died => [count_kill], }
        hashed { transform, health, }
    }
}

timed_world!(World, time);
```

Write all five sections in this order. Write `name { }` for an empty section.

- `components`: `column_name: Type`. You can add hooks in square brackets.
- `resources`: public fields. `World::new` takes them in the listed order.
- `messages`: queues with two buffers.
- `events`: `Type => [observer, ..]`. The observers run in the listed order.
- `hashed`: the columns that `state_hash` reads. Their types must implement `StateHash`.

Use `timed_world!(World, time)` to let `App` control the clock.
Write one `world!` in each module.

Hooks and observers are functions that take the world.

<!-- snippet: hooks -->
```rattle
fn enemy_added(world: &mut World, _entity: Entity) {
    world.enemies_alive = world.enemies_alive.saturating_add(1);
}

fn enemy_removed(world: &mut World, _entity: Entity) {
    world.enemies_alive = world.enemies_alive.saturating_sub(1);
}

fn count_kill(world: &mut World, _event: &Died) {
    world.kills = world.kills.saturating_add(1);
}
```

## 3. Spawn and despawn

<!-- snippet: spawn -->
```rattle
fn setup(world: &mut World) {
    // A bundle is one component or a tuple of them.
    let turret = world.spawn((
        Transform::from_xyz(0.0, 1.0, 0.0),
        Velocity(Vec3::zero()),
        Health(100),
    ));
    // A child moves with its parent.
    let barrel = world.spawn(Transform::from_xyz(0.0, 0.0, -1.0));
    let _ = world.set_parent(barrel, turret);
}

/// Inside the app, spawn through `commands`: the entity id is good at once, the components arrive
/// when the system returns.
fn spawn_enemies(world: &mut World) {
    world.spawn_timer.tick(world.time.delta_ns);
    if world.spawn_timer.just_finished() {
        let _ = world.commands.spawn(
            &mut world.entities,
            (Transform::from_xyz(5.0, 0.0, 0.0), Velocity(Vec3::new(-1.0, 0.0, 0.0)), Health(20), Enemy),
        );
    }
}
```

| Immediate (`&mut World`) | Queued (`world.commands`) |
|---|---|
| `spawn(bundle)`, `spawn_empty()` | `commands.spawn(&mut world.entities, bundle)` |
| `insert(e, bundle)` | `commands.insert(e, bundle)` |
| `remove::<T>(e)` | `commands.remove::<T>(e)` |
| `despawn(e)` with all descendants | `commands.despawn(e)` |
| `trigger(event)` | `commands.trigger(event)` |
| `set_parent(child, parent)`, `remove_child_of(child)` | `commands.insert(child, ChildOf(parent))` |

Read a component with `world.get::<T>(e)` or with its column, for example `world.health.get(e)`.
A despawned `Entity` never finds a component again. This is also true after the engine uses its slot again.

Commands run in queue order. A hook can queue a command. That command runs directly after the current command.
The app applies the queue after each system.

## 4. Queries

<!-- snippet: query -->
```rattle
fn movement(world: &mut World) {
    let dt = world.time.delta_secs();
    query!(world, (entity, t: mut transform, v: ref velocity) {
        t.translation = t.translation + v.0.scale(dt);
    });
}

fn hurt_enemies(world: &mut World) {
    query!(world, (entity, t: ref transform) filter(with enemy, with health) {
        if t.translation.x() < 1.0 {
            world.damage.send(Damage { target: entity, amount: 10 });
        }
    });
}
```

The first name is the entity. Each other item names a column.

| Item | Meaning |
|---|---|
| `name: ref column` | the component must exist; read it |
| `name: mut column` | the component must exist; read and write it |
| `name: opt_ref column` | an `Option`; the component can be absent |
| `name: opt_mut column` | an `Option` that you can write |

Filters are `with`, `without`, `added`, `changed` and `or(..)`.
You can use `continue` and `break` in the body.

- `mut` marks a component as changed when the query visits it.
- A query holds its columns. Use `world.commands` to add or remove components.

## 5. More world features

These examples use a second world.

<!-- snippet: f_imports -->
```rattle
use rb_app::diagnostics::{Level, Log, Store};
use rb_app::{App, Computed, Label, Stage, StateValue, SubState, TimedWorld, Time, system, timed_world};
use rb_ecs::{ChildOf, Entity, Observers, StateHash, Hasher, entity_event, par_query, query, trigger_at, world};
use rb_math::{Quat, Vec3};
use rb_tasks::{Job, Pool, Task, spawn};
use rb_transform::{GlobalTransform, Transform, global_of, propagate_changed};
```
<!-- snippet: f_types -->
```rattle
#[derive(Clone, Copy, Drop)]
pub struct Speed(pub u32);

#[derive(Clone, Copy, Drop)]
pub struct Armor(pub u32);

#[derive(Clone, Copy, Drop)]
pub struct Fighter(pub u32);

#[derive(Clone, Copy, Drop)]
pub struct Frozen;

/// A global event. You can also queue it as a command.
#[derive(Clone, Copy, Drop)]
pub struct Heal(pub Entity);

/// An entity event. It moves up the parents while `going` is true.
#[derive(Clone, Copy, Drop)]
pub struct Blow {
    pub going: bool,
    pub force: u32,
}
```
<!-- snippet: f_hooks -->
```rattle
fn light_armor() -> Armor {
    Armor(1)
}

fn health_replaced(world: &mut World, _entity: Entity) {
    world.replaced = world.replaced.saturating_add(1);
}

fn fighter_despawned(world: &mut World, _entity: Entity) {
    world.lost = world.lost.saturating_add(1);
}

fn heal(world: &mut World, event: &Heal) {
    if let Some(fighter) = world.fighter.get_mut(event.0) {
        fighter.0 = fighter.0.saturating_add(10);
    }
}
```
<!-- snippet: f_world -->
```rattle
world! {
    pub struct World {
        components {
            fighter: Fighter [require: light_armor, on_replace: health_replaced, on_despawn: fighter_despawned],
            armor: Armor,
            speed: Speed,
            frozen: Frozen,
            transform: Transform,
            global: GlobalTransform,
        }
        resources {
            time: Time,
            blows: Observers<World, Blow>,
            replaced: u32,
            lost: u32,
        }
        messages { }
        events { Heal => [heal], }
        hashed { fighter, }
    }
}

timed_world!(World, time);
entity_event!(World, Blow, blows, |blow| blow.going);
```

The hooks are `on_add`, `on_insert`, `on_replace`, `on_remove` and `on_despawn`.
`require: f` inserts the value of `f()` if the entity has no component of that type.
Do not make two components require each other.

### Optional and "or" queries

<!-- snippet: f_queries -->
```rattle
/// The sum of the speeds. An entity without a speed counts as 1.
pub fn total_speed(world: &mut World) -> u32 {
    let mut total: u32 = 0;
    query!(world, (entity, f: ref fighter, s: opt_ref speed) {
        total = total.saturating_add(match s {
            Some(speed) => speed.0,
            None => 1,
        });
    });
    total
}

/// Counts the fighters that are slow or cannot move.
pub fn held_back(world: &mut World) -> u32 {
    let mut count: u32 = 0;
    query!(world, (entity, f: ref fighter) filter(or(with speed, with frozen)) {
        count = count.saturating_add(1);
    });
    count
}
```

### Entity observers

An entity observer runs for one entity. `add_any` adds an observer for all entities.
The event moves to the parent while `propagates` gives `true`.

<!-- snippet: f_observers -->
```rattle
fn soak(world: &mut World, target: Entity, blow: &mut Blow) {
    let armor = match world.armor.get(target) {
        Some(armor) => armor.0,
        None => 0,
    };
    blow.force = blow.force.saturating_sub(armor);
}

fn wound(world: &mut World, target: Entity, blow: &mut Blow) {
    if let Some(fighter) = world.fighter.get_mut(target) {
        fighter.0 = fighter.0.saturating_sub(blow.force);
        blow.going = false;
    }
}

/// The blow starts on the shield. Its parent is the fighter.
pub fn strike(world: &mut World, fighter: Entity, shield: Entity, force: u32) {
    world.blows.add(shield, soak);
    world.blows.add(fighter, wound);
    trigger_at(world, shield, Blow { going: true, force });
}
```

The component hooks are the only lifecycle observers. You cannot add them while the program runs.

### Custom commands

A queued event is a custom command. You cannot queue a closure.

<!-- snippet: f_commands -->
```rattle
/// A queued event is a custom command. It runs when the queue is applied.
pub fn ask_heal(world: &mut World, entity: Entity) {
    world.commands.trigger(Heal(entity));
}
```

## 6. Messages

<!-- snippet: messages -->
```rattle
fn apply_damage(world: &mut World) {
    // The cursor remembers what has been read; keep it in the world between runs.
    let mut read = world.damage_read;
    while let Some(&hit) = world.damage.next(&mut read) {
        let mut died = false;
        if let Some(health) = world.health.get_mut(hit.target) {
            died = health.0 > 0 && health.0 <= hit.amount;
            health.0 = health.0.saturating_sub(hit.amount);
        }
        if died {
            world.trigger(Died(hit.target));
            world.commands.despawn(hit.target);
        }
    }
    world.damage_read = read;
}
```

Each reader keeps its own `Cursor`. A cursor gets each kept message one time, in order.
The engine keeps a message for two message updates.
The app does the update at the start of a frame.
With a Fixed schedule, the app first waits for a fixed step.
A reader that does not run in Fixed must read in each frame.

`world.health.removed().next(&mut cursor)` gives the entities that lost the component.

## 7. Change detection

<!-- snippet: changed -->
```rattle
/// Runs only for entities whose `health` was added or written since this system last ran.
fn report_changes(world: &mut World) {
    query!(world, (entity, h: ref health) filter(changed health, without enemy) {
        let _ = h;
    });
}
```

`added` and `changed` compare with the last run of the current system.
On its first run, a system sees everything.

## 8. Parallel work

Use `par_chunks` for one column.

<!-- snippet: parallel -->
```rattle
/// Bulk work over one column, on four threads.
fn drag(world: &mut World) {
    par_chunks(world.velocity.values_mut(), 4, &|_first: usize, chunk: &mut [Velocity]| {
        for v in chunk {
            v.0 = v.0 * Vec3::splat(0.999);
        }
    });
}
```

Use `par_query!` to write one column and read other columns.

<!-- snippet: f_par_query -->
```rattle
/// Writes one column and reads one column, on four threads.
pub fn run_speeds(world: &mut World) {
    par_query!(world, 4, (entity, f: mut fighter, s: ref speed) {
        f.0 = f.0.saturating_add(s.0);
    });
}
```

`par_chunks` and `par_query!` start threads for each call. Each call costs tens of microseconds.
Use one thread for a small column.

Use a `Pool` when jobs can own their data. Its workers stay alive between calls.

<!-- snippet: f_pool -->
```rattle
/// A job owns its data. It moves to a worker and comes back.
#[derive(Drop)]
pub struct Sum {
    pub values: Vec<u32>,
    pub total: u32,
}

impl Job for Sum {
    fn run(&mut self) {
        let mut total: u32 = 0;
        for &value in self.values.as_slice() {
            total = total.saturating_add(value);
        }
        self.total = total;
    }
}

/// Keep the pool between frames. Call `shutdown` when you do not need it.
pub fn sum_all(pool: &mut Pool<Sum>, jobs: Vec<Sum>) -> Vec<Sum> {
    pool.run(jobs)
}

fn slow_answer() -> u32 {
    42
}

/// Starts work that the game loop polls with `is_finished` and `take`.
pub fn start_loading() -> Task<u32> {
    spawn(slow_answer)
}
```

A job must not panic. If a job panics on a worker, `run` does not return.

## 9. The app

<!-- snippet: state_type -->
```rattle
#[derive(Clone, Copy, Drop)]
pub enum Screen {
    Menu,
    Playing,
}

impl StateValue for Screen {
    fn code(self) -> u32 {
        match self {
            Screen::Menu => 0,
            Screen::Playing => 1,
        }
    }
}
```
<!-- snippet: app -->
```rattle
const MOVE: Label = Label(1);
const HIT: Label = Label(2);

fn playing(world: &World) -> bool {
    world.screen.is(Screen::Playing)
}

fn start(world: &mut World) {
    world.screen.set_if_neq(Screen::Playing);
}

fn drive_screen(world: &mut World) -> Option<Transition> {
    world.screen.apply()
}

#[derive(Clone, Copy, Drop)]
pub struct Combat;

impl Plugin<World> for Combat {
    fn build(&self, app: &mut App<World>) {
        app.add(Stage::Fixed, system(apply_damage).label(HIT).after(MOVE));
        app.add(Stage::Fixed, system(hurt_enemies).before(HIT).after(MOVE));
    }
}

pub fn build() -> App<World> {
    let mut app = App::new(World::new(
        Time::new(),
        State::new(Screen::Menu),
        Cursor::new(),
        0,
        0,
        Timer::repeating(500_000_000),
    ));
    let screen = app.add_state(drive_screen);
    app.add_system(Stage::Startup, setup);
    app.add_system(Stage::OnEnter(screen, 0), start);
    app.add(Stage::Fixed, system(spawn_enemies).run_if(playing));
    app.add(Stage::Fixed, system(movement).label(MOVE).run_if(playing));
    app.add_plugin(Combat);
    app.add_system(Stage::Update, drag);
    app.add_system(Stage::PostUpdate, transforms);
    app.add_system(Stage::Last, report_changes);
    app
}
```

One frame runs these schedules in this order:
First, PreUpdate, state transitions, Fixed, Update, PostUpdate, Last, Render.
Fixed runs 60 times in each second of virtual time. Startup runs one time.

- Systems of one schedule run in the order that you add them.
- `.label`, `.before` and `.after` change the order.
- A cycle sets `app.ordering_cycle`. The systems still run.
- `.run_if(f)` takes `fn(&World) -> bool`.
- `add_state` gives a number. Use it in `Stage::OnEnter`, `OnExit` and `OnTransition`.
- `world.time.pause()` stops virtual time. `set_speed_permille(500)` gives half speed.

### Chains, sets and ambiguities

<!-- snippet: f_order -->
```rattle
const INPUT: Label = Label(10);
const MOVEMENT: Label = Label(11);
const SPEED_DATA: u32 = 1;

fn read_keys(_world: &mut World) {}
fn choose(_world: &mut World) {}
fn walk(_world: &mut World) {}
fn animate(_world: &mut World) {}

fn alive(world: &World) -> bool {
    world.lost < 3
}

pub fn order(app: &mut App<World>) {
    let mut first = Vec::new();
    first.push(system(read_keys).label(INPUT));
    first.push(system(choose).label(INPUT).writes(SPEED_DATA));
    app.chain(Stage::Update, first);
    app.add(Stage::Update, system(walk).label(MOVEMENT).reads(SPEED_DATA));
    app.add(Stage::Update, system(animate).reads(SPEED_DATA));
    app.set_before(Stage::Update, INPUT, MOVEMENT);
    app.set_run_if(Stage::Update, MOVEMENT, alive);
}
```

A label on two or more systems makes a set.
`app.ambiguities()` gives pairs of systems that use the same data and have no order.
It only sees the data that you declare with `reads` and `writes`.

### Computed states and sub states

<!-- snippet: f_states -->
```rattle
#[derive(Clone, Copy, Drop)]
pub enum Mode {
    Calm,
    Danger,
}

impl StateValue for Mode {
    fn code(self) -> u32 {
        match self {
            Mode::Calm => 0,
            Mode::Danger => 1,
        }
    }
}

/// A computed state follows the data. A sub state exists only while its parent state permits it.
pub fn update_modes(mode: &mut Computed<Mode>, aim: &mut SubState<Mode>, health: u32) {
    let next = if health < 30 { Mode::Danger } else { Mode::Calm };
    let _ = mode.apply(Some(next));
    let _ = aim.apply(mode.is(Mode::Danger), Mode::Calm);
}
```

### Log and measurements

<!-- snippet: f_diagnostics -->
```rattle
const FRAME_NS: u32 = 1;

pub fn record(log: &mut Log, store: &mut Store, frame: u64, frame_ns: u64) {
    store.record(FRAME_NS, frame_ns);
    if frame_ns > 33_000_000 {
        log.write(Level::Warn, frame, "slow frame");
    }
}
```

No plugin fills the log or the store. Your systems must do this.

## 10. Transforms

Give an entity a `Transform`. `propagate` adds its `GlobalTransform` and writes it, parents first.
Forward is -Z.

<!-- snippet: f_transform -->
```rattle
pub fn transforms(world: &mut World) {
    propagate_changed(&world.child_of, &world.children, &world.transform, &mut world.global, world.last_run);
}

/// Moves `child` below `parent` and keeps its place in the world.
pub fn keep_place(world: &mut World, child: Entity, parent: Entity) {
    let child_now = global_of(&world.child_of, &world.transform, child);
    let parent_now = global_of(&world.child_of, &world.transform, parent);
    if let (Some(c), Some(p)) = (child_now, parent_now) {
        let local = Transform::relative_to(c.compute_transform(), p.compute_transform());
        if world.set_parent(child, parent) {
            let _ = world.insert(child, local);
        }
    }
}

pub fn orbit(transform: &mut Transform, center: Vec3, angle: f32) {
    transform.rotate_around(center, Quat::from_yaw(angle));
    transform.rotate_local_x(0.1);
}
```

`propagate_changed` computes only the changed subtrees.
It does not see a write that you make outside a system after the last run.

## 11. Headless runs

`app.update(real_ns)` takes the frame time from you. No engine code here reads a clock.
`app.state_hash()` includes the clocks, the entity count and the hashed columns. It does not include resources.

<!-- snippet: headless -->
```rattle
fn never(_world: &World) -> bool {
    false
}

#[test]
fn a_headless_run_is_repeatable() panics_only_if { ⊤ } {
    let mut first = build();
    let mut second = build();
    first.run(600, 16_666_667, never);
    second.run(600, 16_666_667, never);
    assert!(first.state_hash() == second.state_hash());
    assert!(first.world.kills > 0);
    assert!(first.world.enemies_alive as usize == first.world.enemy.len());
}
```

## Common problems

- An operator on a plain `f32` needs a proof that the result is not NaN. Calculate with `Vec3` or `rb_lanes::Real`.
- Integer `+` needs a proof that it cannot overflow. Use `saturating_add` or `wrapping_add`.
- A crate with `#![never_panics]` cannot call the app loop without a `panics_only_if` contract.
