# rb_math: mutation checks

Date: 2026-12-23. `rb_gmath` was folded into `rb_math`, which is now `#![never_panics]`, as is `rb_lanes`.
Command: `bazel build //rb_math` in `~/rb/ws/sim`; each mutation was refused, the restored build exited 0.

| Mutation in `vec.rt` | Refused goal |
|---|---|
| `to_array` swaps two lanes | `returns-clause-first_three` |
| `from_array` swaps two lanes | `from_array` contract `first_three` |

`bazel test //rb_math:rb_math_test //rb_transform:rb_transform_test //rb_asset:rb_asset_test //rb_render/... //rb_pbr/...`
passed after the change.
