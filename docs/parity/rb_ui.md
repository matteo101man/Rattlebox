# rb_ui: parity with Bevy

"done" means a test in the crate covers it.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Flexbox layout | partial | layout.rt | row/column, grow, gap, padding, margin, align, justify, percent, absolute, equal-column grid; no flex wrap, shrink, min/max |
| Node backgrounds, borders, rounded corners, gradients | partial | draw.rt | drawn and looked at in the gallery; quads not asserted by tests |
| Text and image nodes | partial | draw.rt |  |
| Button and interaction states | done | interact.rt | `keys_and_mouse_drive_widgets` |
| Slider, checkbox | done | interact.rt | `keys_and_mouse_drive_widgets`, `a_toggle_flips_on_enter` |
| Focus and keyboard navigation | done | interact.rt | next/previous order only, not spatial |
| Scrolling, overflow clipping | done | layout.rt, draw.rt, interact.rt | vertical only; test grid_paragraph_scroll_field_and_tween |
| UI picking with z order | partial | interact.rt hit | tree order only |
| Animation | partial | anim.rt, interact.rt | tweens and easing (test), focus glow, entrance, bar trail; no keyframe clips |
| Grid layout | partial | layout.rt | equal columns, rows of one height; test |
| Rich text spans, wrapping | partial | rich.rt | three colour tags, one face and size a paragraph; line count tested |
| Text input widget | done | interact.rt | one line, no selection; test |
