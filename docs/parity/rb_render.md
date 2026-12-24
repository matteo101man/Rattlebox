# rb_render parity

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Frustum culling | done | rb_render/src/math.rt | tested |
| Sorted and batched phases | partial | rb_render/src/sort.rt, rb_pbr/src/draw.rt | the sort is tested, the batching is not |
| Render graph | partial | rb_render/src/graph.rt | skips unused passes only |
| Occlusion culling, visibility ranges, render layers | missing |  |  |
