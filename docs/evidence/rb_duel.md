# rb_duel: evidence

Date: 2026-12-23.

## Mutation check

`scene.rt` `score`: the winner's point given to the other side. `bazel build //rb_duel`, exit 1:

```
goal returns-clause-first_wins_alone: winner == 1 -> result.1 == two
```

Restored build exit 0.

## Tests

`bazel test //rb_duel:rb_duel_test`: a match ends and repeats from its seed; the way goes round a wall; the
computer breaks the only door between the two, and a new round mends it.

## The real files

`house_sim assets 500` (see docs/guide/gameplay.md for the figures), `failures: 0`:

- player and rival: 29 clips, 1016 frames each, palettes finite; hilt off either hand 0.0 mm; loop gap
  0.00 mm; foot slip mean and max equal to `validation.txt` for all five walk and run clips.
- timings from `characters.json` equal `Table::builtin()`.
- house: 107 walls, 5 floor slabs, 60 breakables, 1252 pieces; doors two light cuts do not break: 0.
- 500 master duels: 2044 breakables broken (mean 4.08 a duel), 0 fighters stuck, lowest feet -0.50 m (the
  garden floor), 500 bodies limp, highest joint of a fallen body 1.00 m, hash 9f2e4dcb1ea522a2.

This is not a Bazel test.
