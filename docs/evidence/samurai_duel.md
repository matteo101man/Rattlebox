# examples/samurai_duel: evidence

Date: 2026-12-23. RTX 3090 through WSLg.

## The contract, checked by mutation

`num.rt` `lock_share`: `ensures bounded { result ≤ 1000 }`. With the body's `saturating_mul(125).min(1000)`
replaced by `saturating_mul(300)`, `bazel build //examples/samurai_duel` was refused:

```
error: `num-lock_share` has goals that its tactic doesn't prove
    goal returns-clause-bounded, line 72 : ⟦result ≤ 1000⟧ where result = saturating_mul.result
```

Restored, it built. (Changing only `.min(1000)` to `.min(1200)` is not refused: the bound holds without it.)

## Real input

`test_input.sh`: synthetic X11 events to the running game (1600x900), checked against `--dump` lines; 35 checks,
all ok on the last run, and the game left with status 0. Title, settings by keyboard with the file written and
written again, a mouse click on "Begin the duel", step away sheathed and drawn, walking, every attack, guard,
sheathe, Tab, mouse movement turning the view, focus loss pausing, F11 to 1920x1080 and back, pause, training
with a rival that stands. The window was checked not to be black (title, duel, full screen) with
`tools/check_window.py`. Earlier runs failed single checks when another window took the focus.

## Pictures

`shots.sh` took title, settings, moves, intro, draw, stance, clash, parry, door breaking, debris, hit, finishing
blow, the fall, pause, victory and training; a sheet of them was looked at. Six are in `docs/images/duel_*.png`
(public characters).

## Launchers

`rattlebox.sh` is what the runs above used. It takes its paths from `tools/env.sh`.

## Not checked

See `docs/KNOWN_ISSUES.md`.
