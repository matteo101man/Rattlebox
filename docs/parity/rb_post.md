# rb_post parity

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Bloom | partial | bloom_*.frag | 6 levels; no test |
| Tonemapping | partial | composite.frag | ACES fit and AgX fit; both looked at in pictures (house_viewer 14, 15); no image test |
| Vignette | partial | composite.frag | no test |
| MSAA | partial | rb_pbr targets | 1x, 2x or 4x (`Settings::samples`) |
| Render scale, quality levels | partial | rb_pbr `Settings` | `next_scale` bounds proved |
| FXAA | partial | composite.frag | after Lottes; looked at in pictures, no image test |
| SMAA, TAA, CAS, depth of field, motion blur, auto exposure | missing |  |  |
| UI rendering | partial | rb_post/src/ui.rt | rounded, bordered, rotated, textured, scissored quads; byte layout tested |
