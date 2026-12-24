# Rendering

How Rattlebox draws: the crates, how to run the viewer, how to use `rb_pbr`, and what was measured.

## The scene API for a game

Depend on `//rb_pbr`, `//rb_render` (the connection and the UI list), `//rb_color`, `//rb_math` and
`//rb_platform` (the window). This surface is meant to stay: additions, not changes.

```rattle
use rb_pbr::{Camera, DYNAMIC, HIDDEN, HouseKit, Kit, NO_SHADOW, Renderer, Scene, ShadowSizes, materials, open_model};
use rb_render::{Gpu, UiList};

// Once. The host listens on `socket` before or shortly after this.
let mut gpu = match Gpu::connect(socket) { Some(g) => g, None => .. };
if !gpu.open(window.id(), 1920, 1080) { .. }
let mut renderer = Renderer::new(&mut gpu, 1920, 1080, rb_color::Grade::dusk(), ShadowSizes { cube: 768, sun: 2048 });
let house = HouseKit::load(&mut renderer, &mut gpu, assets);       // assets: the folder with house/ and characters/
let model = open_model(assets, "characters/player.glb");
let map = materials(&mut renderer, &mut gpu, &model, None);
let player = Kit::skinned(&mut renderer, &mut gpu, &model, &map);
let model = open_model(assets, "characters/katana.glb");
let map = materials(&mut renderer, &mut gpu, &model, None);
let katana = Kit::rigid(&mut renderer, &mut gpu, &model, &map);    // the same for rival and scabbard
let mut scene = Scene::new();
house.light(&mut scene);                                           // lamps and moon, once
let mut ui = UiList::new();
gpu.flush();

// Each frame.
scene.begin();                                                     // objects, joints, sprites, trails, patches
house.still.all(&mut scene, Affine::identity(), 0);
house.doors.node(&mut scene, node, 0);                             // an intact door, screen or prop
house.props.piece(&mut scene, node, body.position, body.rotation, DYNAMIC | NO_SHADOW);
player.character(&mut scene, palette.as_slice(), place);           // palette: rb_anim::pose::palette
katana.all(&mut scene, place * hand, DYNAMIC);
scene.trails.push(..); scene.sprites.push(..);
renderer.draw(&mut gpu, &scene, camera, &ui, seconds);
gpu.present();                                                     // waits for the frame before last
```

### What each thing is

- **`Kit`**: one model sent once. Node numbers are the glTF file's. `find(name)`, `nodes()`, `at_rest(node)`;
  `node(scene, node, flags)` draws one node's mesh where the file has it, `node_at(scene, node, affine, flags)`
  anywhere, `piece(scene, node, position, rotation, flags)` as `rb_physics::debris` poses a body, `all(..)` every
  node, `character(..)` a skinned one. `node` does not draw children; the house's files have none.
- **`HouseKit`**: `still`, `doors` (doors.glb), `props` (props.glb), `data` (house.json as `rb_asset` reads it).
  Lightmaps are already set, including on fracture pieces.
- **Doors and props with `rb_duel`**: while an item is unbroken draw its own node
  (`house.doors.find(data.doors[i].node)`); once any piece is off, draw its attached fracture nodes instead and
  every `scene.debris.bodies` entry with `piece`. `body.kind & 0xffff` is the node; `PROP_PIECE` picks the kit.
  A slid door: `node_at` with its new place.
- **Flags**: `DYNAMIC` = it may move; `NO_SHADOW`; `HIDDEN`. An object that is absent is simply not drawn, so
  visibility needs no flag.
- **Shadows and `scene.still_version`**: shadows of things without `DYNAMIC` are cached. Increase
  `still_version` whenever the set or place of those things changes (a door breaks or starts to slide). That
  redraws the cached maps (one lamp a frame), so do it on events, not each frame. Loose debris: `DYNAMIC | NO_SHADOW`.
- **Lights**: `scene.lights` is in `house.json`'s order (the moon is `scene.sun`). A broken lamp: set
  `scene.lights[i].intensity = 0.0` and keep its place; removing it would move the others' shadow maps.
  Flicker by writing `intensity` each frame.
- **Trails**: `Trail { points, color }`, oldest point first, each `TrailPoint { base, tip, strength }` with
  strength 1 newest, 0 gone. The viewer uses colour `[1.2, 1.35, 1.8, 0.4]`.
- **Fading**: `kit.node(&mut scene, node, faded(0.35))` (or `DYNAMIC | faded(a)`; `rb_pbr::faded`) draws an
  object at that opacity by leaving out pixels in a 4x4 pattern, for a door between the camera and the
  fighters. 1 is solid, 0 gone, steps of 1/16. Its shadow stays whole.
- **Pixel art**: `renderer.ui_texture_nearest(gpu, handle, w, h, pixels)` in place of `ui_texture`.
- **Patches**: `Patch { corner, right, down, uv, color }`, a flat rectangle in the world with no light or shadow.
  With a `uv` its shape is the alpha of UI texture `scene.patch_texture` (1 is the glyph atlas), so it draws text in 3D.
  Push the ones behind first. For solid letters see `examples/samurai_duel/src/words.rt`. At most 1365.
- **Sprites**: `Sprite { position, size, color, motion, kind }`, kinds `SPARK` (adds light; colour above 1
  blooms), `SPLINTER`, `DUST`, `BLOOD` (only with `renderer.settings.blood`), `DECAL` (`motion` is the surface
  normal). Given anew each frame.
- **UI**: the `UiList` of `ui-draw.md`; textures through `renderer.ui_texture`.
- **Camera**: `Camera { eye, target, fov_y /* vertical, radians */, near, far }`.
- **Window**: on `Event::Resize(w, h)` call `renderer.resize(&mut gpu, w, h)`.

### Limits

8192 objects a frame (one per node drawn; all 1252 fracture pieces fit), 1024 joints, 32 lights of which the
first 10 with `shadows` cast them, 8192 sprites, about 1300 trail quads, 256 materials, 128 kits.
Past a limit, the rest is left out.

`engine/examples/house_viewer/src/{main,actors}.rt` are a working use of all of this.

## Processes

The game process is pure Rattle with a full verdict. It encodes commands (`rb_gpu::encode`) and sends them over a
unix socket to `rb_gpu_host`, the only program with foreign calls, which checks each with
`rb_gpu::Resources::accept` and runs it with OpenGL 4.6 through `rb_gl`. A refused command, or a shader that
does not compile, comes back as an `ERROR` reply with text; the host keeps running. Meshes, textures and
materials are sent once; a frame of the house with two characters is about 32 KB.

| crate | holds |
|---|---|
| `rb_gpu` | protocol: opcodes, encoder, decoder, replies, the live-resource validator |
| `rb_gl`, `rb_gpu_host` | OpenGL and GLX |
| `rb_render` | client connection, maths, frustum culling, draw sorting, render graph, UI quad list |
| `rb_color` | colour conversion and the grading table |
| `rb_pbr` | materials, geometry, lights, shadows, the frame; shaders in `engine/rb_pbr/src/shaders` |
| `rb_post` | bloom, tonemap, grade, vignette, the UI pass; shaders in `engine/rb_post/src/shaders` |

Shaders sit under `src/` because `include_str!` only reads inside the crate's source root.

## Running it: the host

```
rb_gpu_host SOCKET [--sync-timers] [--fps=30] [--no-limit] [--at-once] [--counter] [--stats]
```

Start it with `mesa_glthread=true` in its environment (Mesa then submits on its own thread), and with
`LD_LIBRARY_PATH=/usr/lib/wsl/lib GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA`.
`engine/examples/house_viewer/run.sh` does this.

The host draws into textures of its own and puts frames in the window itself (`rb_gpu_host/src/present.rt`,
`screen.rt`): a compute shader packs the picture as the X server takes it, the pixels are read back, sent in
bands into an off-screen pixmap over a second X connection, and one `CopyArea` puts the whole pixmap in the
window. So the window never holds half of one frame and half of another. `glXSwapBuffers` is not used (it did
tear), and neither is EGL (its window stays black under WSLg).

- A frame is shown while the next is made. That is **one frame of extra delay** (16.7 ms at 60) plus about 3 ms
  of copying. `--at-once` shows each frame as soon as it is drawn, at the cost of waiting for the GPU.
- Frames are shown at most 60 a second, evenly (sleep, then watch the clock). `--fps=30` and `--no-limit`
  change that.
- `gpu.vsync` has no effect: there is no screen refresh to follow.
- `--counter` draws each frame's number as blocks at the top, middle and bottom; `--stats` prints the time of
  each stage when the host ends.

`bash tools/test_visible.sh WORKSPACE` reads the window itself while each program runs and fails if it is black
or if the three counters ever differ. A captured frame (`present_and_capture`) says nothing about the window.

## The viewer

```
tools/wsl.sh tools/agent_build.sh NAME build //rb_gpu_host //examples/house_viewer
# in Linux, from ~/rb/ws/NAME
bash examples/house_viewer/run.sh shots /tmp/shots        # 17 pictures, as PPM
bash examples/house_viewer/run.sh duel /tmp/duel 20       # the fight close up: fps and frame-time percentiles
bash examples/house_viewer/run.sh bench /tmp/bench 30     # scripted camera path
bash examples/house_viewer/run.sh empty /tmp/e 12         # presents a cleared screen: the window system's floor
bash examples/house_viewer/run.sh free                    # WASD, Q/E, arrows, Escape
HOST_FLAGS=--sync-timers bash examples/house_viewer/run.sh duel /tmp/duel 20     # GPU time of each pass
```

Options after the seconds: `quality=1|2|3`, `msaa=4|2|1`, `fxaa=1`, `scale=75`, `moving=N`, `interval=N`,
`proxy=0`, `shadows=0`, `ssao=0`, `bloom=0`, `texlimit=1024`, `keep=0`, `agx=1`, `auto=16667`.

Pictures 0 to 12 are the camera places of `assets/house/preview/01..13`, 13 is a duel close-up, 14 adds a spot
light, dust, splinters, blood and stains, 15 is 14 with AgX, 16 is 14 after `resize` to 1280x720. `free` was
never driven by hand, and the window itself was never resized by a window manager.

## Settings and quality

`renderer.settings` may change at any time; `set_quality` takes `Quality::Low`, `Medium` or `High` (the default).

| | Low | Medium | High |
|---|---|---|---|
| samples (`samples`, `fxaa`) | 1 + FXAA | 1 + FXAA | MSAA 4x |
| `render_scale` | 75 % | 100 % | 100 % |
| SSAO | off | on | on |
| lamps redrawing movers (`moving_lights`) | 1 | 2 | 3 |
| each does so every (`shadow_interval`) | 2nd frame | 2nd frame | frame |
| `texture_limit` (set before loading) | 1024 | none | none |

Automatic render scale: set `settings.target_us` (16667 for 60 fps) and call `renderer.adapt(frame_us)` once a
frame. Every 45 frames it moves the scale by 10 between 50 and 100 (`next_scale`, whose bounds are proved). The
UI is drawn at the window's size. Seen working: a target of 8 ms took the scale to 50, one of 16.7 ms left it
at 100.

## Lower level

`Renderer::texture`, `pixels`, `material(MaterialDesc)` and `geometry(GeometryBuilder)` with `Object` are what
`Kit` is made of. `Light::shadow_near` must clear a lamp's own shade and burner. `Settings::moving_lights` (3) is
how many lamps redraw moving casters each frame; the others keep their cached map.

## The frame

1. Shadows: a cube array for lamps and one map for the sun or moon, each as a cached still map and a sampled
   map with the moving casters drawn over it. Only the faces that need it are copied and redrawn.
2. Depth prepass, then SSAO at half size with a blur.
3. Lit pass into 4x MSAA RGBA16F: metallic-roughness with Bevy's BRDF, normal/ORM/emissive/occlusion maps,
   the baked lightmap on UV1 (`pow(texel, 2.2) * 4`), sphere-light highlights, 12-tap soft shadows,
   translucent back-lit paper, height fog, sky; then blended surfaces, sprites and blade trails.
4. Resolve, bloom (6 levels), exposure, ACES (or AgX), grading table, vignette, dither, UI.

`rb_render::graph` skips passes whose result nothing reads.

## Frame rates (2026-12-23)

RTX 3090 through WSLg (Mesa 25.2.8, D3D12), Windows 10, `duel` mode (the house, two swordsmen, trail, sparks,
HUD), High. "Load" is the 1-minute load average on 20 threads that other agents shared; in some runs another
agent's game was also drawing.

**Three different rates.** What the game makes, what reaches the X server, and what Windows shows.

| the game makes (host's limit) | size | fps | p50 ms | p95 ms | p99 ms | load |
|---|---|---|---|---|---|---|
| limit 60 | 1920x1080 | 57.0 to 58.9 | 16.6 to 16.7 | 18.5 to 19.1 | 19.4 to 21.8 | 1.2 to 3.0 |
| limit 60 | 1600x900 | 58.8 | 16.7 | 18.6 | 19.8 | 2.0 |
| `--at-once`, limit 60 | 1920x1080 | 58.3 | 16.7 | 18.3 | 19.1 | 2.1 |
| `--no-limit` | 1920x1080 | 79.3 | 11.8 | 15.4 | 18.1 | 3.2 |

The X server receives every one: `tools/check_display.py` counted 57 to 61 new frames each second at a limit of
60, and no torn read in any run.

**What Windows shows depends on WSLg.** `tools/count_windows.ps1` copies a strip of the screen and counts the
frame numbers that appear (about 75 looks a second, so it can't see more than that). Limit of 60:

| WSLg state | size | new frames shown each second | torn reads |
|---|---|---|---|
| shared memory works | 1920x1080 | 55 to 58 (two runs of 8 s) | 4 and 2 of 597 |
| shared memory works | 1600x900 | 58 to 60 (one run of 8 s) | 2 of 597 |
| "COPY MODE" in the window title | both | 11 to 29 | 6 to 30 of about 440 |

In copy mode, `weston.log` has `use_gfxredir = 0` after a failed `rdp_allocate_shared_memory`.
`wsl --shutdown` and a new start corrected this on the test computer.

Time of the host's stages, 1920x1080, microseconds a frame: start of readback 4700 to 5500 (this includes
waiting for the GPU), copy out of the GPU's buffer 1000 to 1700, `PutImage` 1100 to 3000, `CopyArea` and the
wait for the server under 100.

**Cost of building a frame.** Measured earlier with a presenter that showed nothing, so only the comparisons
hold, not any frame rate: one draw call each was much faster than multi-draw-indirect (the host does that),
coarse shadow casters were faster with the same picture, and MSAA 4x, 2x and FXAA differed by nothing
measurable. The game process used about a tenth of the CPU time of the host. GL timestamps are constant on
this driver, so GPU times come only from `--sync-timers`.

## Missing

Light shafts; TAA and SMAA; cascaded sun shadows; distance levels of detail; portal or occlusion culling;
reflection probes; compressed textures (515 MB are sent at load; the process holds 1.9 GB of the card);
persistent or orphaned buffer updates (not tried: a frame uploads about 32 KB). Frames pass through the CPU (8 MB each at 1080p). The host leaves with `_exit`,
because tearing the context down crashes in Mesa's D3D12 driver.
