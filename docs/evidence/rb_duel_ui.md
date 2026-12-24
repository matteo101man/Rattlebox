# rb_duel_ui: evidence

## Mutations refused by the build (2026-12-23)

Script: each line changes one body, builds, and restores. All three were refused.

```
$ sed -i 's/Command::Back => from,/Command::Back => screen,/' rb_duel_ui/src/model.rt
45c45
<         Command::Back => from,
---
>         Command::Back => screen,
$ bazel build //rb_duel_ui
ERROR: ~/rb/ws/ui/rb_duel_ui/BUILD.bazel:3:15: Checking the theorem of //rb_duel_ui:rb_duel_ui.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule targ

error: `model-next_screen` has goals that its tactic doesn't prove
  --> rb_duel_ui/src/model.rt:36:1
   |
36 | pub fn next_screen(screen: Screen, from: Screen, command: Command) -> Screen
   | ^
--
    goal returns-clause-back_returns, line 52 : ⟦command ≡ types.model-Command.Back → result ≡ from⟧ where from = args.from, command = args.command, result = match-command.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `std.Path.◌≡◌ known.match-command.value known.args.from`, at `known.args.from` = `Rattle.rb_duel_ui.types.Settings`, `known.ma
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
```

```
$ sed -i 's/        age.saturating_mul(12).min(1000)/        age.saturating_mul(13)/' rb_duel_ui/src/model.rt
142c142
<         age.saturating_mul(12).min(1000)
---
>         age.saturating_mul(13)
$ bazel build //rb_duel_ui
ERROR: ~/rb/ws/ui/rb_duel_ui/BUILD.bazel:3:15: Checking the theorem of //rb_duel_ui:rb_duel_ui.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule targ

error: `model-callout_alpha` has goals that its tactic doesn't prove
   --> rb_duel_ui/src/model.rt:136:1
    |
136 | pub fn callout_alpha(age: u32) -> u32
    | ^
--
    goal returns, line 145 : ⟦result ≤ 1000⟧ where result = if-age-ge1400.value
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
```

```
$ sed -i 's/saturating_mul(1000) \/ FADE_MILLIS$/saturating_mul(1001) \/ FADE_MILLIS/' rb_duel_ui/src/front.rt
33c33
<     FADE_MILLIS.saturating_sub(age).min(FADE_MILLIS).saturating_mul(1000) / FADE_MILLIS
---
>     FADE_MILLIS.saturating_sub(age).min(FADE_MILLIS).saturating_mul(1001) / FADE_MILLIS
$ bazel build //rb_duel_ui
ERROR: ~/rb/ws/ui/rb_duel_ui/BUILD.bazel:3:15: Checking the theorem of //rb_duel_ui:rb_duel_ui.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule targ

error: `front-fade_alpha` has goals that its tactic doesn't prove
  --> rb_duel_ui/src/front.rt:30:1
   |
30 | pub fn fade_alpha(age: u32) -> u32
   | ^
--
    goal returns, line 33 : ⟦result ≤ 1000⟧ where result = saturating_mul.result / 320
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.rb_duel_ui.contracts.front-fade_alpha-ensures-as-written {𝓁} record {} known.this-call known.args.age (Prim.Native.Nat.�
      -- at `Prim.Native.Nat.◌/◌ known.saturating_mul.result 320` = `1001`, `known.saturating_mul.result` = `320320`, `known.saturating_sub.result` = `320`, `known.min.result` = `320`, `Prim.Nativ
      -- = `320320`, `Prim.Native.Nat.◌%◌ known.saturating_mul.result 320` = `0`, `known.args.age` = `0`
```

## GPU against the software compositor (2026-12-23)

`bash examples/ui_gallery/run.sh compare DIR`, RTX 3090:

```
title: mean difference 22/1000 of a step, 0/1000 of pixels differ by more than 16: same
settings: mean difference 20/1000 of a step, 0/1000 of pixels differ by more than 16: same
loading: mean difference 34/1000 of a step, 0/1000 of pixels differ by more than 16: same
hud: mean difference 18/1000 of a step, 0/1000 of pixels differ by more than 16: same
lock: mean difference 15/1000 of a step, 0/1000 of pixels differ by more than 16: same
pause: mean difference 10/1000 of a step, 0/1000 of pixels differ by more than 16: same
victory: mean difference 2/1000 of a step, 0/1000 of pixels differ by more than 16: same
defeat: mean difference 2/1000 of a step, 0/1000 of pixels differ by more than 16: same
widgets: mean difference 28/1000 of a step, 0/1000 of pixels differ by more than 16: same
font: mean difference 0/1000 of a step, 0/1000 of pixels differ by more than 16: same
kanji: mean difference 0/1000 of a step, 0/1000 of pixels differ by more than 16: same
host errors 0
compare: ok
```

Pictures (GPU captures): docs/evidence/ui/{title,settings,loading,hud,lock,pause,victory,defeat,kanji}.png.

## All test targets of the ui author (2026-12-23)

`bazel test ... --remote_download_outputs=all`: rb_platform, rb_audio, rb_audio_device, rb_duel_audio, rb_input, rb_text, rb_ui, rb_duel_ui, rb_gizmos, rb_pick: 10 of 10 pass. tools/audit.sh: ok.

GPU tour, 14 s at 1920x1080 while other agents compiled (load average 35 on 20 cores): 109.8 frames a second, worst frame 64 ms, 145 of 1539 frames over 16.7 ms. A run under lighter load: 336 frames a second, none over 25 ms.
