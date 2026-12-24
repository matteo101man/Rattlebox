# Assets

`rb_asset` turns files into data: GLB models, PNG and JPEG images, WAV and Ogg Vorbis sounds, and the JSON files
beside them. `rb_codec` holds the decoders. Nothing here talks to the GPU or the sound card: you get plain
`rb_data` values.

Each block below is from `engine/rb_asset/src/guide.rt`, which `//rb_asset:rb_asset_test` compiles and runs.
Add these dependencies: `//rb_asset`, `//rb_data`, `@rattle//library/std`.

```rattle
use rb_asset::characters::Characters;
use rb_asset::{AssetServer, Change, Error, Handle, LoadState, all_of};
use rb_data::{Model, Sound};
```

## Add your own model

1. In Blender, choose File, Export, glTF 2.0, and the format "glTF Binary (.glb)". Keep "+Y Up" on and "Apply
   Modifiers" on. One unit is one metre.
2. Put the file below `assets/`. Only put files there that you may publish.
3. Check it:

       bash tools/wsl.sh tools/agent_build.sh YOU build //rb_inspect </dev/null
       ~/rb/ws/YOU/bazel-bin/rb_inspect/rb_inspect assets/props/lantern.glb

   Run the second command inside the Linux system, from the repository root. It prints what was found, or why the file is refused, and
   then exits with status 1.
4. Ask a server for it. The call returns at once, and the file is read on its own thread.

<!-- asset-snippet: model -->
```rattle
/// A model of yours: where it is drawn from and what to play on it.
#[derive(Drop)]
pub struct Lantern {
    pub model: Handle<Model>,
    pub ring: Handle<Sound>,
}

#[unconfined]
#[partial]
pub fn request(server: &mut AssetServer) -> Lantern {
    Lantern {
        model: server.load_model("assets/props/lantern.glb"),
        ring: server.load_sound("assets/props/ring.wav"),
    }
}
```

5. Ask whether it is there. `all_of` puts several states together: failed if one failed, loading if one is
   still loading.

<!-- asset-snippet: state -->
```rattle
/// Loaded only when every part is.
pub fn state(server: &AssetServer, lantern: &Lantern) -> LoadState {
    all_of(&[server.models.state(lantern.model), server.sounds.state(lantern.ring)])
}
```

6. Draw what it holds. An `Instance` names a mesh and gives its place in model space.

<!-- asset-snippet: spawn -->
```rattle
/// The node numbers and meshes to draw, or nothing while the model is loading.
pub fn drawables(server: &AssetServer, lantern: &Lantern) -> Vec<rb_asset::spawn::Instance> {
    match server.models.get(lantern.model) {
        Some(model) => rb_asset::spawn::instances(model),
        None => Vec::new(),
    }
}
```

A node keeps the name it has in Blender, so you can find the parts that your game cares about.

<!-- asset-snippet: find -->
```rattle
/// The node called "flame" in Blender, with everything below it.
pub fn flame(model: &Model) -> Vec<u32> {
    match rb_asset::spawn::find_node(model, b"flame") {
        Some(node) => rb_asset::spawn::subtree(model, node),
        None => Vec::new(),
    }
}
```

## Every frame

`update` takes over the loads that finished. `drain` then gives what happened, in order: `Added`, `Modified`,
`Removed`, `Failed`. A renderer uploads on the first two and frees on the third. `wait` blocks until every load
is done, which suits a loading screen and tests.

<!-- asset-snippet: events -->
```rattle
/// Once a frame: take over finished loads and look at what changed. The number of models to upload to the GPU.
pub fn frame(server: &mut AssetServer) -> usize {
    server.update();
    let mut changes = Vec::new();
    server.models.drain(&mut changes);
    let mut uploads = 0usize;
    for change in changes.as_slice() {
        match change {
            Change::Added(_) | Change::Modified(_) => uploads = uploads.saturating_add(1),
            Change::Removed(_) | Change::Failed(_, _) => {}
        }
    }
    uploads
}
```

## References

`load_*` and `add` give one reference. Asking again for the same path gives the same handle and one more
reference. `retain` adds one, `release` gives one back, and the last removes the asset. References are counted by
hand: a `Handle` is a plain number that you may copy, and dropping a copy does nothing. A handle of a removed
asset answers `Unknown`, also after its place is used again.

<!-- asset-snippet: release -->
```rattle
/// Give back what `request` gave. The model goes when nothing else holds it.
pub fn done(server: &mut AssetServer, lantern: &Lantern) {
    server.models.release(lantern.model);
    server.sounds.release(lantern.ring);
}
```

## Hot reload

`reload_changed` looks at the time and size of each file that was loaded, and loads the changed ones again. The
old value stays until the new one is ready, and stays for good if the new file is refused. Then you get `Failed`.

<!-- asset-snippet: reload -->
```rattle
/// Call about once a second while developing: a file that you saved again is loaded again.
#[unconfined]
#[partial]
pub fn watch(server: &mut AssetServer) {
    server.reload_changed();
}
```

## Embedded files

<!-- asset-snippet: embedded -->
```rattle
/// Bytes that are part of the program, under a path of your choice.
#[unconfined]
#[partial]
pub fn embedded(server: &mut AssetServer, bytes: &[u8]) -> Handle<Model> {
    server.insert_memory("embedded/cube.glb", bytes);
    server.load_model("embedded/cube.glb")
}
```

Use `include_bytes!` to make the bytes part of the program. `insert_memory` again, followed by `reload(path)`,
replaces an asset.

## Cameras, lights, extras and morph targets

`rb_data::Model` has no place for these, so `load_scene` returns them beside the model. In Blender, turn on
"Custom Properties" (they arrive as `extras`) and "Punctual Lights" when you export. A camera or light looks
along the -Z axis of its node. `scene::morph` adds morph targets to a mesh by their weights, on the CPU.

<!-- asset-snippet: scene -->
```rattle
/// Cameras, lights, `extras` and morph targets of a file.
pub fn door_nodes(bytes: &[u8]) -> Result<Vec<u32>, Error> {
    let scene = rb_asset::load_scene(bytes)?;
    let mut out = Vec::new();
    for node in 0..scene.model.nodes.len() {
        let node = (node & 0xffff_ffff) as u32;
        let kind = scene.extras(node).and_then(|e| e.get("kind")).and_then(|k| k.as_bytes());
        if kind == Some(b"door") {
            out.push(node);
        }
    }
    Ok(out)
}
```

The server's `load_model` gives the `Model` alone.

## Sounds and music

`load_sound` decodes a whole WAV or Ogg Vorbis file into 16-bit samples. For a long piece in WAV, read it in
blocks. Ogg Vorbis has no streaming reader.

<!-- asset-snippet: music -->
```rattle
/// A long WAV file, a quarter of a second at a time.
#[unconfined]
#[partial]
pub fn play(path: &str) -> Result<usize, Error> {
    let mut stream = rb_asset::files::open_wav(path)?;
    let step = (stream.rate() / 4) as usize;
    let mut block = Vec::new();
    let mut frames = 0usize;
    loop {
        let n = stream.read(step, &mut block)?;
        if n == 0 {
            return Ok(frames);
        }
        frames = frames.saturating_add(n);
        // Hand `block` to the mixer here.
    }
}
```

## Characters with another skeleton

A character manifest (`characters.json`) can have a `roles` table that says which joint plays which part, such as
`hand_r_weapon`, `hips` or `head`. `Characters::joint` gives the joint's name, or the role itself if the table
does not list it.

<!-- asset-snippet: roles -->
```rattle
/// The joint of a character that holds the weapon, whatever its file calls it.
pub fn weapon_hand(model: &Model, characters: &Characters) -> Option<u32> {
    rb_asset::spawn::find_node(model, characters.joint(b"hand_r_weapon"))
}
```

To bring a whole character set, see `own-characters.md`.

## Screenshots

`rb_asset::files::save_screenshot(path, width, height, rgba)` writes RGBA8 pixels, the top row first, as PNG.
It does not read the pixels from the GPU: that is the renderer's work.

## What is refused or ignored

| input | what happens |
|---|---|
| `.gltf` with separate files, images or buffers outside the file | refused: export as `.glb` |
| lines, points, strips and fans | refused: triangle lists only |
| cubic spline animation | turned into linear keys, 8 for each segment |
| node matrices | turned into translation, rotation and scale; shear is lost |
| morph weight animation | in `Scene::weight_tracks`; a cubic spline keeps its keys only |
| samplers, texture transforms, extensions other than lights and emissive strength | ignored |
| missing normals or tangents | made; tangents are close to MikkTSpace but not equal at mirrored seams |
| JPEG: arithmetic coding, CMYK, 12 bit | refused; the EXIF orientation is not applied |
| KTX2, DDS, Basis, FLAC, MP3 | no decoder |

A model that loads has all its indices in range: mesh indices are below the vertex count, a parent comes before
its children, and materials, images, skins and tracks refer to things that exist. This is proved for `load_glb`.

## Private files

Files that you may not publish go in `assets_private/`, which git ignores. Point your game at the directory with
an argument; do not embed such files in a program that you share.
