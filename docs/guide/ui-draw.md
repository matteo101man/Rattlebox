# Drawing the UI

This page is the interface between the UI (`rb_ui`, `rb_text`) and the renderer. The UI makes a list of
quads. The renderer draws the list over the tonemapped frame. The UI needs no GPU code.

## The crate

Depend on `//rb_render`. The types are pure data and builds with proofs.

```rattle
use rb_render::{NO_CLIP, UI_TEXTURES, UiList, UiQuad};
```

## Rules

- Positions are **window pixels**. The origin is the **top left**. y goes **down**.
- Colours are **sRGB**, `[r, g, b, a]` bytes, with straight (not premultiplied) alpha.
- Quads are drawn in the order that you push them.
- The whole list is one draw call. Clip rectangles and textures do not split it.
- A texture handle is a number from 1 to `UI_TEXTURES` (7). 0 means no texture.
- The texel is multiplied by the quad's colour. Textures are sampled with linear filtering, no mipmaps.

## API

```rattle
let mut ui = UiList::new();
ui.clear();                                          // at the start of a frame

ui.rect(x, y, width, height, [r, g, b, a]);          // a plain rectangle
ui.image(rect, uv, tint, texture);                   // rect: [x, y, w, h], uv: [u0, v0, u1, v1]

let mut q = UiQuad::new(x, y, width, height, color); // then change what you need
q.color_bottom = [0, 0, 0, 200];                     // vertical gradient
q.radius = 6.0;                                      // rounded corners, pixels
q.border = 2.0;                                      // border width, pixels, inside the rect
q.border_color = [220, 200, 150, 255];
q.rotation = 0.785398;                               // radians, clockwise, about the centre
ui.push(q);

ui.push_clip(x, y, width, height);                   // nests: the overlap applies
ui.pop_clip();
```

`ui.quads` is public (`Vec<Clipped>`, a quad and its clip rectangle) if a test wants to look.

## Textures and the glyph atlas

A UI texture is straight-alpha RGBA8, rows from the top, `uv (0, 0)` at the top left of the first row.
For a glyph atlas, put white in rgb and the coverage in alpha. Then the quad's colour is the text colour.

Make the atlas as `width`, `height` and `Vec<u8>` (`rb_data::Image` is good). The application gives it to
the renderer one time:

```rattle
renderer.ui_texture(&mut gpu, handle, width, height, pixels);      // make it (handle 1..=7)
renderer.ui_texture_update(&mut gpu, handle, x, y, width, height, pixels);  // change a part
```

Your crate does not call these. Give the application the pixels and the handle number that your quads use.

## Frame

The application passes `&UiList` to the renderer with each frame. An empty list costs nothing.

## Screen size

Lay out from the window size that the application gives you. It can change (window resize).
