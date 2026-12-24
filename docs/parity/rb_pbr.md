# rb_pbr parity

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| `StandardMaterial` metallic-roughness | partial | rb_pbr/src/shaders | no clearcoat, anisotropy or refraction; seen in captures, no test |
| Point, spot, directional lights | partial | rb_pbr | 32 lights, not clustered; spot looked at in house_viewer 14 |
| Shadow maps with soft filtering | partial | rb_pbr/src/frame.rt | cached cube and 2D maps; no cascades |
| Lightmaps | partial | pbr.frag | the decode of house.json; seen in captures |
| Skinning | partial | scene.vert | 1024 joints in all, tried with 76 a skin; no morph targets |
| SSAO | partial | ssao.frag | own half-size filter, not GTAO |
| Fog | partial | pbr.frag | height fog only |
| Decals, particles | partial | fx.vert, fx.frag | flat quads; not Bevy decals |
| Reflection probes, SSR, atmosphere, meshlets | missing |  |  |
