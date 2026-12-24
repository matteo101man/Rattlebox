# UI, text, input, gizmos and picking

## A screen

A game builds a `Ui` once, keeps the node ids, and each frame runs three calls:

```rust
let mut ui = Ui::new();
let menu = ui.panel(0, Style::column().flow(Justify::Center, Align::Center, 12)
    .sized(Size::Percent(100), Size::Percent(100)));
let start = ui.button(menu, Style::text(Face::Bold, 30, PAPER).sized(Size::Px(440), Size::Px(58)), "Begin");

// each frame
input.begin_frame();
for &e in window.poll().as_slice() {
    if let Some(i) = from_event(e) { input.feed(i); }
}
let events = ui.update(&input, millis);     // Clicked, Changed, Focused, Back
ui.layout(&mut text, width, height);
list.clear();
ui.draw(&mut text, &mut list);              // rb_render::UiList
```

The renderer needs the glyph atlas as UI texture `ATLAS_TEXTURE` (1): upload `atlas_rgba(&text)` with
`ui_texture`, and again when `text.atlas.version` changes (see `ui-draw.md`). Without a GPU,
`rb_ui::soft::draw` draws the list into a pixel buffer.

Widgets: panel, label, button, menu item, slider, toggle, health bar (left or right, with a pale stretch
for what was just lost), posture bar (grows from the middle), image, brush stroke, ink circle. Keys: up,
down and Tab move the focus, left, right and the wheel move a slider, Enter or Space choose, Escape gives
`Back`.

## Text

`rb_text` carries its own font, drawn as strokes in `glyphs.rt`, so it may be published: `Face::Regular`,
`Bold` and `Brush`, printable ASCII, some symbols and 14 kanji. `Text::add_font` loads a TrueType file
with `glyf` outlines as `Face::User`; it has only been tested on a small font made in the test.

## Input

`InputState` holds what is down, pressed and released this frame. `ActionMap` maps actions to codes and can
rebind them. `PressBuffer` keeps a press for some frames for combat. `Recording` stores every input with its
tick; `Replay::feed` gives the same inputs at the same ticks.

## Gizmos and picking

`Gizmos` collects lines, boxes, spheres, capsules, axes and labels; `draw(view_proj, ...)` appends them to a
`UiList`, over the picture. `rb_pick` has ray tests and `camera_ray` for the ray under a pixel.

## Window

`rb_platform::Window`: `set_fullscreen`, `set_icon`, `capture_pointer` (hides the pointer and reports
`Event::MouseDelta`), `Text`, `Wheel`, `Focus` and `Resize` events. Key repeat gives more `Text`, not more
`KeyDown`.

## Examples

`examples/ui_gallery`: `shots DIR` draws the title screen, pause menu, duel HUD, widget page, font sheet and
gizmo view as PNG (copies in `docs/evidence/ui/`); `window` shows them (keys 1 to 4, F11); `check` exercises
the window functions. The backdrops are painted in code.

## Limits

The software compositor takes 70 to 190 ms for a 1920x1080 frame, so the windowed examples are not smooth
at large sizes; the game should draw the list with the renderer. No text wrapping, scrolling, IME or gamepad.

## The game's screens (`rb_duel_ui`)

`Front` holds the screens. Each frame: `front.frame(&mut model, &mut input, millis)` gives the commands (begin, quit,
settings changed and so on) and has already applied them to the `Model`; `front.draw(&model, &mut text, &mut list,
width, height, backdrop)` fills the UI list, laid out at 1920 by 1080 and scaled to the window. With `backdrop: None`
the menus sit over whatever is behind them (the title darkens the left side for that); `backdrop::gate_at_night()`
is the painted alternative. The game writes health, posture, rounds and callouts into `model.hud` and applies
`model.settings` itself. The HUD does not show the callouts or the blade lock: the game draws them as solid letters in
the world (`examples/samurai_duel/src/words.rt`), where they happen.

On the GPU, `examples/ui_gallery/src/gpu.rt` shows the whole of it: upload the atlas rows that `text.atlas.take_dirty()`
names, then `rb_post::UiPass::draw`. `bash examples/ui_gallery/run.sh window|tour|compare` from the workspace root.

## Paragraphs, grids, scrolling, text fields

- `ui.paragraph(parent, style, "one [g]gold[/] word")` wraps at the node's width; `[g]`, `[r]`, `[d]` colour words.
  Give it a width; its height follows the lines.
- `style.columns = 3` makes a node a grid of equal columns.
- `ui.scroll_box(parent, style)` cuts its children to its box; the wheel moves it and keyboard focus is kept in view.
- `ui.field(parent, style, "text")` is a one-line text field; `Changed` on edits, `Clicked` on Enter. Within one
  frame, typed characters are applied before editing keys.
- `Tween` and `ease` move numbers over time; `ui.set_opacity` fades a subtree.
- `ui.cursor_at(x, y)` names the pointer shape; `window.set_cursor_shape(k)` sets it (0 arrow, 1 hand, 2 text, 3 sideways).
- `window.set_clipboard(bytes)`, `window.request_paste()`, then `window.take_paste()` after polling.

## Gamepad, touch, picking

`rb_input::Gamepad::read` takes the bytes of an evdev device (24-byte records). WSL has no pad device, so it has only
seen recorded bytes. `Touches` follows fingers; nothing produces touch events on X11 here yet.
`rb_pick::events::Pointer` turns any hit test into over, out, down, up and click events that climb a parent table;
`ray_mesh` is a hit test for triangle meshes.
