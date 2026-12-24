# rb_transform: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| Transform, GlobalTransform | done | `transform.rt` | GlobalTransform is added by propagate, not as a required component |
| Parent-first propagation | done | `propagate.rt` | `propagate` recomputes all; `propagate_changed` skips unchanged subtrees |
| look_at, look_to, axis rotations, directions | done | `transform.rt` |  |
| rotate_around, translate_around, rotate_local_*, TransformHelper, compute_transform | done | `transform.rt`, `global_of` | `relative_to` does the arithmetic of reparent_in_place |
