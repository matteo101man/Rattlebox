# rb_physics: mutation checks

Date: 2026-12-23. Each body was broken in the private copy `~/rb/ws/sim` and built with `bazel build //rb_physics`;
the file was restored after each one, and the restored build exited 0.

## Debris overfills

`debris.rt` `spawn`: `self.count < self.capacity` became `<=`. Exit code 1.

```
goal returns-then-count-capacity-clause-capped: self.old.count ≤ self.old.capacity → self.new.count ≤ self.old.capacity
```


## Rerun after round 2

2026-12-23, same method: refused again with exit 1: debris overfills. The restored build exited 0.
