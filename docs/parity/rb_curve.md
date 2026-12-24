# rb_curve: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| EaseFunction | partial | `ease.rt` | 24 of Bevy's; no Quint, no in/out forms of Expo, Back, Elastic, Bounce |
| Cubic splines: Bezier, Hermite, Cardinal, B-spline | partial | `spline.rt` | Catmull-Rom only of the cardinal family; no NURBS |
| Cyclic curves | done | `spline.rt` | Catmull-Rom |
| Curve trait, combinators, sampling by arc length | missing |  | length only |
