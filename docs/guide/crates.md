# The support crates

Each section shows one short use of one crate. The code comes from `engine/examples/guide/src/crates.rt`.
The guide test builds and runs it. Run `python tools/doc_snippets.py` after you change the code.

<!-- snippet: c_imports -->
```rattle
use rb_bounds::{Aabb, Ray, Sphere};
use rb_curve::{Ease, Spline};
use rb_data::Mesh;
use rb_dev::{Dump, FrameGraph};
use rb_math::Vec3;
use rb_mesh::{capsule, plane, torus};
use rb_noise::Noise;
use rb_random::Rng;
use rb_reflect::{Scalar, reflect_struct, set_path};
use rb_fuzzy::search;
use rb_inspector::{Inspect, Panel, Part};
use rb_utils::{Bloom, SmallMap};
use rb_utils::text::{clip, clock};
use rb_scene::{Component, Scene};
use rb_settings::Settings;
```

## rb_random

`Rng::new(seed)` makes a generator. The same seed gives the same sequence.
It is not safe for cryptography.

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

## rb_noise

`Noise` gives value noise and gradient noise. The pattern repeats after 256 units on each axis.

<!-- snippet: c_noise -->
```rattle
pub fn height_at(noise: &Noise, x: f32, z: f32) -> f32 {
    noise.fbm3(Vec3::new(x, 0.0, z), 4, 0.5)
}
```

## rb_curve

`Ease` changes a value from 0 to 1 with a curve shape. `Spline` makes a path through points.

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

## rb_bounds

This crate has boxes, spheres, capsules and ray tests. It does not do collision response. rb_physics does that.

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

## rb_mesh

Each builder gives an `rb_data::Mesh` with normals and tangents. Y is up.
The second UV set is a copy of the first one.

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

## rb_reflect

`reflect_struct!` and `reflect_enum!` list the fields of a type. Then tools can read and change them by name.
The macros do not support tuple structs, generic types or list fields.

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

## rb_scene

A scene is text. A `prefab` is a named set of components. An `entity` can start from a prefab and patch it.
A parent must come before its children. A base prefab must come before the prefab that uses it.

```
prefab "lantern"
  light warmth=0.8 range=5
entity "porch" from="lantern"
  light range=9
```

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

## rb_fuzzy

`search` gives the candidates that contain the letters of the query in order, the best one first.

<!-- snippet: c_fuzzy -->
```rattle
/// The number of the best command for what the player typed.
pub fn best_command(typed: &str) -> Option<usize> {
    let commands = ["open map", "open inventory", "save game"];
    match search(typed, &commands, 5).as_slice().get(0) {
        Some(hit) => Some(hit.index),
        None => None,
    }
}
```

## rb_utils

`SmallMap` is a sorted list of pairs. `Bloom` answers "perhaps" or "no". The `text` module clips and formats.

<!-- snippet: c_utils -->
```rattle
pub fn seen_and_named() -> String {
    let mut seen = Bloom::new(1024, 4);
    seen.insert(7);
    let mut names: SmallMap<u32> = SmallMap::new();
    names.insert(7, 100);
    let mut out = clip("a very long lantern name", 12);
    out.push(' ');
    out.push_str(clock(83_400).as_str());
    out
}
```

## rb_inspector and rb_remote

Implement `Inspect` for your world. For an `rb_ecs` world, `inspect_world!` does it.
`Panel` is the data of an inspector. `rb_remote::handle` answers one request. `Server` serves a unix socket.
The server is off until you call `Server::listen`. Do not turn it on in a released game.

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

```
remote_cli /tmp/game.sock serve 30 &        # a small demo world
remote_cli /tmp/game.sock list
remote_cli /tmp/game.sock get 1
remote_cli /tmp/game.sock set 1 health now 77
```

## rb_settings

A settings file has `key = value` lines. Declare each key with its default before you load the file.
`load` gives the numbers of the lines that it cannot use.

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

## rb_dev

`FrameGraph` keeps the last frame times. `Dump` writes `name value` lines. rb_ui draws the result.

<!-- snippet: c_dev -->
```rattle
pub fn overlay(graph: &mut FrameGraph, frame_ns: u64) -> String {
    graph.push(frame_ns);
    let bars = graph.bars(33_000_000, 40);
    let mut dump = Dump::new();
    dump.line("fps_tenths", graph.fps_tenths());
    dump.line("bars", bars.len() as u64);
    String::from(dump.text())
}
```
