# rb_anim: mutation checks

Date: 2026-12-23. Each body was broken in the private copy `~/rb/ws/sim` and built with `bazel build //rb_anim`;
the file was restored after each one, and the restored build exited 0.

## play keeps the old state

`animator.rt` `play`: `self.current = state;` removed. Exit code 1.

```
goal returns-clause-plays_it: self.new.current ≡ state
```


## Rerun after round 2

2026-12-23, same method: refused again with exit 1: play keeps the old state. The restored build exited 0.
