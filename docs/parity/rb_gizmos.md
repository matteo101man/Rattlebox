# rb_gizmos: parity with Bevy

"done" means a test in the crate covers it.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Lines, boxes, circles, arcs, spheres, capsules, axes | done | lib.rt | line counts tested |
| Text gizmos | done | project.rt |  |
| Depth-tested gizmos, line joints, gizmo groups | missing | - | drawn over the picture as UI quads |
| Arrows, grids | done | lib.rt | test arrows_and_grids_add_their_lines (could not be run while rb_gpu did not build, see evidence) |
