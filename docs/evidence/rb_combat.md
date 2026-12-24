# rb_combat: mutation checks

Date: 2026-12-23. Each body was broken in the private copy `~/rb/ws/sim` and built with `bazel build //rb_combat`;
the file was restored after each one, and the restored build exited 0.

## Health rises from a hit

`vitals.rt` `wound`: `saturating_sub` became `saturating_add`. Exit code 1.

```
error: `vitals-wound` has goals that its tactic doesn't prove
    goal returns: target.new.health ≤ target.old.health
```

## A swing damages twice

`land`: `swing.done ||` removed. Exit code 1.

```
goal returns-clause-once: swing.old.done ≡ true → target.new.health ≡ target.old.health
```

## A dead attacker damages

`land`: `attacker.health == 0 ||` removed. Exit code 1.

```
goal returns-clause-dead_deals_nothing: attacker.health ≡ 0 → target.new.health ≡ target.old.health
```

## A dead fighter acts

`fighter.rt` `step`: the dead branch returns `acted: true`. Exit code 1.

```
goal returns-then-not-alive-clause-dead_stays_dead: self.old.vitals.health ≡ 0 → result.acted ≡ false
```

## A dead fighter strikes

`striking`: the alive test removed. Exit code 1.

```
goal returns-clause-dead_never_strikes: self.vitals.health ≡ 0 → result ≡ false
```

## A guard lets damage through

`land`: the guarding branch calls `wound`. Exit code 1.

```
goal returns-clause-guard_holds: defence ≡ Guarding → blow.frontal → blow.blockable → target.new.health ≡ target.old.health
```


## Rerun after round 2

2026-12-23, same method: refused again with exit 1: health rises, double damage, dead attacker damages, dead fighter strikes (four of the six above). The restored build exited 0.
