# Bevy to Rattlebox cookbook

This page shows ideas from Bevy next to the Rattlebox equivalent.
The Bevy blocks are short sketches that the authors of Rattlebox wrote. No build compiles them.
The Rattlebox blocks come from `engine/examples/guide`, and the build compiles them.
Rattlebox is not a complete port. See `docs/STATUS.md`.

## The main differences

| Bevy | Rattlebox |
|---|---|
| A system declares its data in its parameters. | A system is a function of `&mut World`. |
| `#[derive(Component)]` registers a type. | The `world!` macro lists all components. |
| The scheduler runs systems in parallel. | Systems run one after the other. You ask for parallel work inside a system. |
| Components can be added at run time. | The set of components is fixed at build time. |

## Components and the world

Bevy:

```rust
#[derive(Component)]
struct Health(u32);

#[derive(Component)]
struct Enemy;
```

Rattlebox declares the types, and then lists them in one world.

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

## Spawn entities

Bevy:

```rust
fn setup(mut commands: Commands) {
    let base = commands.spawn((Transform::from_xyz(0.0, 1.0, 0.0), Health(100))).id();
    commands.spawn((Transform::from_xyz(0.0, 0.0, -1.0), ChildOf(base)));
}
```

Rattlebox:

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

## Queries

Bevy:

```rust
fn movement(time: Res<Time>, mut movers: Query<(&mut Transform, &Velocity)>) {
    for (mut transform, velocity) in &mut movers {
        transform.translation += velocity.0 * time.delta_secs();
    }
}
```

Rattlebox names the columns in a `query!` macro. `mut` writes a column and `ref` reads it.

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

Bevy reads an optional component with `Option<&Speed>`, and combines filters with `Or`.
Rattlebox uses `opt_ref` and `or(...)`.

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

## Change detection

Bevy:

```rust
fn report(changed: Query<&Health, (Changed<Health>, Without<Enemy>)>) {
    for _health in &changed {}
}
```

Rattlebox:

<!-- snippet: changed -->
```rattle
/// Runs only for entities whose `health` was added or written since this system last ran.
fn report_changes(world: &mut World) {
    query!(world, (entity, h: ref health) filter(changed health, without enemy) {
        let _ = h;
    });
}
```

## Messages

Bevy:

```rust
fn apply(mut hits: MessageReader<Damage>, mut health: Query<&mut Health>) {
    for hit in hits.read() {
        if let Ok(mut h) = health.get_mut(hit.target) {
            h.0 = h.0.saturating_sub(hit.amount);
        }
    }
}
```

Rattlebox has no hidden reader state. Your world keeps a `Cursor` for each reader.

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

## Events and observers

Bevy:

```rust
#[derive(EntityEvent)]
#[entity_event(propagate, auto_propagate)]
struct Blow {
    entity: Entity,
    force: u32,
}

fn soak(mut blow: On<Blow>, armor: Query<&Armor>) {
    if let Ok(a) = armor.get(blow.entity) {
        blow.force = blow.force.saturating_sub(a.0);
    }
}
```

Rattlebox keeps the observers in a resource. The event carries a flag that stops the propagation.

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

## Hooks and required components

Bevy:

```rust
#[derive(Component)]
#[require(Armor)]
struct Fighter(u32);
```

Rattlebox writes the requirement and the hooks in the component list of `world!`.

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

## Plugins, order and run conditions

Bevy:

```rust
app.add_systems(Update, (read_keys, choose).chain())
    .add_systems(Update, walk.after(choose).run_if(alive));
```

Rattlebox:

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

Rattlebox does not find access conflicts from the function types.
You declare `reads` and `writes`, and `ambiguities` then reports conflicts without an order.

## States

Bevy:

```rust
#[derive(States, Default, Clone, PartialEq, Eq, Hash, Debug)]
enum Screen {
    #[default]
    Menu,
    Playing,
}

app.init_state::<Screen>()
    .add_systems(OnEnter(Screen::Playing), start_round);
```

Rattlebox gives each value of a state a number.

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

## Parallel work

Bevy:

```rust
movers.par_iter_mut().for_each(|(mut health, speed)| health.0 += speed.0);
```

Rattlebox:

<!-- snippet: f_par_query -->
```rattle
/// Writes one column and reads one column, on four threads.
pub fn run_speeds(world: &mut World) {
    par_query!(world, 4, (entity, f: mut fighter, s: ref speed) {
        f.0 = f.0.saturating_add(s.0);
    });
}
```

Bevy starts background work with a task pool and a future.
Rattlebox has no futures. A job owns its data, or a function runs on a thread and you poll it.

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

## Transforms

Bevy computes `GlobalTransform` in a plugin. In Rattlebox, you add the propagation system.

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

## Random numbers, curves and shapes

Bevy and its users often take these from `bevy_math` or other crates.

<!-- snippet: c_random -->
```rattle
/// The same seed gives the same list on each run.
pub fn scatter(seed: u64, count: u32) -> Vec<Vec3> {
    let mut rng = Rng::new(seed);
    let mut points = Vec::new();
    for _ in 0..count {
        points.push(rng.in_box(Vec3::new(-5.0, 0.0, -5.0), Vec3::new(5.0, 0.0, 5.0)));
    }
    points
}
```

<!-- snippet: c_curve -->
```rattle
/// A closed path through four points, with slow start and slow end.
pub fn patrol_point(progress: f32) -> Vec3 {
    let points = [
        Vec3::new(2.0, 0.0, 0.0),
        Vec3::new(0.0, 0.0, 2.0),
        Vec3::new(-2.0, 0.0, 0.0),
        Vec3::new(0.0, 0.0, -2.0),
    ];
    match Spline::catmull_rom(&points, true) {
        Some(path) => path.position(rb_math::scalar::mul(Ease::SineInOut.apply(progress), 4.0)),
        None => Vec3::zero(),
    }
}
```

<!-- snippet: c_bounds -->
```rattle
/// The distance to the box along the ray, if the ray hits it.
pub fn pick(ray: Ray) -> Option<f32> {
    let crate_box = Aabb::new(Vec3::new(-1.0, 0.0, -1.0), Vec3::new(1.0, 2.0, 1.0));
    crate_box.ray(ray)
}

pub fn near_player(player: Vec3, thing: Aabb) -> bool {
    Sphere { center: player, radius: 2.0 }.intersects_aabb(thing)
}
```

<!-- snippet: c_mesh -->
```rattle
pub fn props() -> Vec<Mesh> {
    let mut meshes = Vec::new();
    meshes.push(plane(10.0, 10.0, 8, 8));
    meshes.push(capsule(0.4, 0.5, 16, 4));
    meshes.push(torus(1.0, 0.2, 32, 8));
    meshes
}
```

## Reflection

Bevy:

```rust
#[derive(Reflect)]
struct Light {
    warmth: f32,
    range: u32,
}
```

Rattlebox lists the fields with a macro.

<!-- snippet: c_reflect -->
```rattle
/// A game type that tools and scene files can read.
#[derive(Drop)]
pub struct Light {
    pub warmth: f32,
    pub range: u32,
}

reflect_struct!(Light { warmth, range });
```

<!-- snippet: c_path -->
```rattle
/// A tool changes one field by its name.
pub fn brighten(light: &mut Light) -> bool {
    set_path(light, "warmth", Scalar::Float(1.0))
}
```

## Scenes, prefabs and settings

Bevy writes prefabs in `.bsn` files or in the `bsn!` macro. Rattlebox has its own text format.

<!-- snippet: c_scene -->
```rattle
/// A prefab, one entity that patches it, and the value that comes out.
pub fn lantern_range() -> u32 {
    let text = "prefab \"lantern\"\n  light warmth=0.8 range=5\nentity \"porch\" from=\"lantern\"\n  light range=9\n";
    match Scene::load(text) {
        Ok(scene) => match scene.nodes.get(0) {
            Some(node) => match node.get("light") {
                Some(light) => match light.read::<Light>() {
                    Some(value) => value.range,
                    None => 0,
                },
                None => 0,
            },
            None => 0,
        },
        Err(_) => 0,
    }
}

/// Writes a value of a reflected type as text.
pub fn save_light() -> String {
    let mut scene = Scene::new();
    if let Some(node) = scene.add("porch", None) {
        let _ = scene.put(node, Component::of("light", &Light { warmth: 0.5, range: 4 }));
    }
    scene.save()
}
```

<!-- snippet: c_settings -->
```rattle
/// The caller reads the file and writes the file.
pub fn volume_from(file_text: &str) -> u64 {
    let mut settings = Settings::new();
    settings.declare("volume", "80");
    let _bad_lines = settings.load(file_text);
    settings.int("volume", 0, 100)
}
```

## Test a game without a window

Bevy:

```rust
let mut app = App::new();
app.add_plugins(MinimalPlugins);
app.update();
```

Rattlebox runs a fixed number of frames and compares a hash of the state.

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

## A new game

Bevy:

```rust
fn main() {
    App::new().add_plugins(DefaultPlugins).add_systems(Startup, setup).run();
}
```

Rattlebox: the engine is a resource of your world. See `docs/guide/start.md` and `engine/examples/hello`.

## Inspect a running game

Bevy has the remote protocol over HTTP. Rattlebox has a unix socket, and it is off until you start it.

<!-- snippet: c_inspect -->
```rattle
/// What an inspector needs from a program: a list, the parts of one entity, and a way to store.
impl Inspect for Light {
    fn entities(&self) -> Vec<u32> {
        let mut out = Vec::new();
        out.push(0);
        out
    }
    fn parts(&self, _entity: u32) -> Vec<Part> {
        let mut out = Vec::new();
        out.push(Part { kind: String::from("light"), fields: rb_reflect::to_fields(self) });
        out
    }
    fn store(&mut self, _entity: u32, kind: &str, fields: &rb_reflect::Fields) -> bool {
        if kind != "light" {
            return false;
        }
        match rb_reflect::from_fields::<Light>(fields) {
            Some(light) => {
                *self = light;
                true
            }
            None => false,
        }
    }
}

/// One step up on the field under the cursor, and one request as a tool sends it.
pub fn inspect(light: &mut Light) -> String {
    let panel = Panel::new();
    let _ = panel.nudge(light, true);
    rb_remote::handle(light, b"{\"op\":\"get\",\"entity\":0}")
}
```

## What has no recipe

Rattlebox has no custom shader materials, no futures and no composable scene system.
It has no drawn entity inspector. `docs/STATUS.md` gives the full list.
