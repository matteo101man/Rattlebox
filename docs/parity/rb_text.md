# rb_text: parity with Bevy

"done" means a test in the crate covers it.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| TrueType fonts | partial | ttf.rt | glyf outlines, cmap 4 and 12, composites; tested on a tiny hand-made font only; no CFF, no hinting, no kerning |
| Glyph atlas | done | atlas.rt | one atlas, cleared when full |
| Layout: lines, spacing, width | partial | lib.rt place, rb_ui rich.rt | wrapping is in rb_ui; no justification |
| Shaping, bidirectional text | missing | - |  |
| (beyond Bevy) built-in original font | done | glyphs.rt, raster.rt | ASCII, a few symbols and 14 kanji |
