# rb_destruct: mutation checks

Date: 2026-12-23. Each body was broken in the private copy `~/rb/ws/sim` and built with `bazel build //rb_destruct`;
the file was restored after each one, and the restored build exited 0.

## One swing counts twice

`durability.rt` `take`: the `last_swing` test removed. Exit code 1.

```
goal returns-clause-unnamed-2: swing ≡ self.old.last_swing → self.new.health ≡ self.old.health
```


## Rerun after round 2

2026-12-23, same method: refused again with exit 1: a door counts a swing twice. The restored build exited 0.
