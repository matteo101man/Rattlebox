# rb_physics2d parity

Bevy has no 2D physics; the nearest is `bevy_math`'s bounding volumes and their casts.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| `Aabb2d`, `BoundingCircle` overlap | done | src/shape.rt | with a normal and depth |
| Ray and volume casts (`RayCast2d`, `AabbCast2d`, `BoundingCircleCast`) | done | src/sweep.rt | as sweeps over one motion; round corners for a circle against a box |
| Rotated boxes, capsules, polygons | missing | | |
| Rigid body solver | missing | | not in Bevy either |
| Spatial grid | partial | src/grid.rt | cell of a point only; the game keeps the lists |
