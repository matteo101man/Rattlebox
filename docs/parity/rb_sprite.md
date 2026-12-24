# rb_sprite parity

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| `Sprite`: size, colour, flip, anchor, rotation | done | src/canvas.rt | |
| Texture atlas | done | src/canvas.rt | equal cells only; no layout with arbitrary rectangles |
| Nine-slicing | done | src/canvas.rt | stretched edges and middle; Bevy's tiled slice mode is missing |
| Tiled image mode | missing | | |
| Z order and batching | done | src/canvas.rt | stable by z; one UI draw call, at most 8192 quads |
| Sprite animation | done | src/anim.rt | loop, once, ping-pong over atlas cells (Bevy leaves this to the game) |
| `Text2d` | partial | src/text.rt | one line with alignment; no wrapping, no spans, no rotation |
| Tile map chunks | partial | src/tilemap.rt | visible range and empty chunks skipped; nothing cached on the GPU, one layer a map |
| 2D camera: position, zoom, window to world | done | src/camera.rt | no rotation, viewports, render targets or layers |
| Pixel-perfect mode | partial | src/camera.rt | whole zoom and pixels; the sampler is linear, so art is uploaded scaled up (`upscale`) |
| `Mesh2d` shapes | partial | src/shapes.rt | rectangle, disc, ring, line, convex polygon in strips; no triangle meshes or 2D materials |
| Sprite picking | missing | | `screen_to_world` gives the point |
| Sprite shaders, lighting | missing | | the UI pass draws after tonemapping |
