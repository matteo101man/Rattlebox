# rb_pick: parity with Bevy

"done" means a test in the crate covers it.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Ray against AABB, OBB, sphere, capsule, triangle | done | lib.rt |  |
| Ray from a camera pixel | done | lib.rt camera_ray |  |
| Mesh picking, pointer events | partial | lib.rt ray_mesh, events.rt | hover, click and bubbling (test); no acceleration structure |
