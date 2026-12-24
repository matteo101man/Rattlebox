# rb_mesh: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| Plane, cuboid, sphere, cylinder, cone, capsule, torus | done | `shapes.rt` | UV sphere only; no icosphere |
| Extrusion | partial | `extrusion` | convex outlines |
| Tangent generation | done | `builder.rt` | per-vertex average, not MikkTSpace |
| 2D primitives (circle, polygon meshes) | missing |  |  |
| Lightmap UVs | missing |  | copy of uv |
