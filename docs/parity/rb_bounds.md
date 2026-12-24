# rb_bounds: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| Aabb, bounding sphere, from points, merge, transform | done | `lib.rt` |  |
| Intersection tests and ray casts | partial | `lib.rt` | Aabb and sphere rays; capsule has containment and sphere overlap only; no OBB (rb_physics has one) |
| Visibility/frustum culling | missing |  | rb_render |
