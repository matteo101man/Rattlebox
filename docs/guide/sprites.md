# 2D games

`rb_sprite` draws in two dimensions and `rb_physics2d` collides. `engine/examples/blocks` is a whole game made
with them, `rb_app`, `rb_ecs`, `rb_input`, `rb_text` and `rb_audio`.

The code blocks below are from `engine/rb_sprite/src/guide.rt` and `engine/rb_physics2d/src/guide.rt`, which the
two crates' tests compile and run. Add `//rb_sprite`, `//rb_physics2d`, `//rb_render` and `//rb_text`.

## The frame

World x goes right and y goes up; angles turn counterclockwise; at zoom 1 a world unit is a pixel. Each frame you
push sprites on a `Canvas`, in any order, and `Canvas::draw` sorts them by `z`, drops what is off the screen and
appends quads to a `rb_render::UiList`. The renderer's UI pass draws that list in one batch.

<!-- sprite-snippet: frame -->
```rattle
/// One frame: fill the canvas, then turn it into the renderer's quads.
pub fn frame(canvas: &mut Canvas, list: &mut UiList, hero: [f32; 2], time_ms: u64)
    panics_only_if { ⊤ }
{
    let camera = Camera2d { center: hero, zoom: 3.0, viewport: [1280, 720], pixel_perfect: true };
    let atlas = Atlas { texture: 2, width: 128, height: 64, columns: 8, rows: 4 };
    let walk = Animation { first: 8, count: 4, frame_ms: 120, mode: Mode::Loop };

    canvas.clear();
    let mut sprite = atlas.sprite(walk.at(time_ms), hero, [16.0, 16.0]);
    sprite.anchor = [0.5, 0.0]; // its feet are at `hero`
    sprite.flip_x = true;
    sprite.z = 5;
    canvas.push(sprite);
    disc(canvas, hero, 6.0, [0, 0, 0, 90], 4);
    line(canvas, [0.0, 0.0], hero, 1.0, [255, 255, 255, 80], 1);

    list.clear();
    let _ = canvas.draw(&camera, list);
}
```

A texture is a UI texture handle from 1 to 7 (see `ui-draw.md`); upload it with `rb_post::UiPass::texture`. The
pass filters linearly. For sharp pixel art, make the picture larger with `rb_sprite::upscale` before you upload
it, and set `pixel_perfect`, which keeps the zoom whole and everything on whole screen pixels.

`camera.screen_to_world` gives the world point under the mouse. `Camera2d::fit` shows a field of a given size in
any window.

## Tiles, panels, text, shapes

<!-- sprite-snippet: tiles -->
```rattle
/// A map of 200 by 100 tiles, 16 units each; only what the camera sees is drawn.
pub fn ground(atlas: Atlas) -> TileMap {
    let mut map = TileMap::new(200, 100, atlas, 16.0);
    map.z = -10;
    for column in 0..200u32 {
        map.set(column, 0, 1);
    }
    map
}
```

<!-- sprite-snippet: panel -->
```rattle
/// A box whose border keeps its width at any size.
pub fn panel(canvas: &mut Canvas, atlas: &Atlas, size: [f32; 2]) {
    let mut sprite = atlas.sprite(0, [0.0, 0.0], size);
    sprite.z = 10;
    canvas.sliced(sprite, Slicing { margins: [4.0, 4.0, 4.0, 4.0], region: [16.0, 16.0], scale: 1.0 });
}
```

<!-- sprite-snippet: words -->
```rattle
pub fn name_tag(canvas: &mut Canvas, text: &mut Text, camera: &Camera2d, above: [f32; 2]) {
    let style = Label { face: Face::Bold, size: 8.0, align: Align::Center, color: [255, 255, 255, 255], z: 20 };
    label(canvas, text, GlyphSheet { texture: 1 }, camera, style, above, "Ren");
}
```

After the labels of a frame, upload the changed rows of `text.atlas` to the glyph texture: white, with the
coverage as alpha (`examples/blocks/src/main.rt` does it).

`rect`, `disc`, `ring`, `line` and `polygon` draw flat shapes. `polygon` fills a convex outline with level
strips; there are no triangle meshes.

One list draws at most 8192 quads. A tile counts as one.

## Collision

`circle_circle`, `rect_rect` and `circle_rect` say whether two shapes overlap and which way out is shortest.
The `sweep_` functions take a motion and give the share of it after which the shapes touch, so that a fast thing
cannot jump through a thin one. A sweep that starts inside a shape reports nothing.

<!-- sprite-snippet: bounce -->
```rattle
/// Moves a ball by `velocity * dt` and bounces it off a wall that it meets on the way, however fast it is.
pub fn step(at: &mut [f32; 2], velocity: &mut [f32; 2], dt: f32, wall: Rect) {
    let ball = Circle { center: *at, radius: 4.0 };
    let motion = [mul(velocity[0], dt), mul(velocity[1], dt)];
    let share = match sweep_circle_rect(ball, motion, wall) {
        Some(hit) => {
            *velocity = reflect(*velocity, hit.normal);
            hit.time
        }
        None => 1.0,
    };
    *at = [add(at[0], mul(motion[0], share)), add(at[1], mul(motion[1], share))];
}
```

`Grid` gives the cell of a point, to look only at what is near.

## The example

    bazel build //rb_gpu_host //examples/blocks:lantern_blocks
    bash examples/blocks/run.sh play

Run these inside the Linux system, in the workspace that holds the copy of `engine/`. `run.sh shots DIR` lets the
built-in player play and saves what the GPU drew. `bazel test //examples/blocks:blocks_test` plays it by script.

The game is in a library without IO (`src/lib.rt` and its modules): `Game::frame` takes the inputs and the frame
time, leaves the sounds to play in `cues`, and `draw` fills a list. That is what lets a test play it to the end,
twice, and compare the two runs.
