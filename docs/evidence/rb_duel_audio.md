# rb_duel_audio: evidence

## Mutations refused by the build (2026-12-23)

```
$ sed -i 's/    } else if pick + 1 < n {/    } else if pick + 1 <= n {/' rb_duel_audio/src/director.rt
95c95
<     } else if pick + 1 < n {
---
>     } else if pick + 1 <= n {
$ bazel build //rb_duel_audio
ERROR: ~/rb/ws/ui/rb_duel_audio/BUILD.bazel:3:15: Checking the theorem of //rb_duel_audio:rb_duel_audio.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library 

error: `director-choose` has goals that its tactic doesn't prove
  --> rb_duel_audio/src/director.rt:85:1
   |
85 | pub fn choose(last: u32, roll: u32, n: u32) -> u32
   | ^
--
    goal returns-clause-within, line 99 : ⟦0 < n → result < n⟧ where n = args.n, result = if-pick-last.value
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
```

```
$ sed -i 's/350 + 8500u32/351 + 8500u32/' rb_duel_audio/src/director.rt
114c114
<                 350 + 8500u32.saturating_sub(quiet_millis).min(6000).saturating_mul(650) / 6000
---
>                 351 + 8500u32.saturating_sub(quiet_millis).min(6000).saturating_mul(650) / 6000
$ bazel build //rb_duel_audio
ERROR: ~/rb/ws/ui/rb_duel_audio/BUILD.bazel:3:15: Checking the theorem of //rb_duel_audio:rb_duel_audio.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library 

error: `director-music_level` has goals that its tactic doesn't prove
   --> rb_duel_audio/src/director.rt:104:1
    |
104 | pub fn music_level(phase: Phase, quiet_millis: u32) -> u32
    | ^
--
    goal returns-clause-bounded, line 117 : ⟦result ≤ 1000⟧ where result = match-phase.value
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
```

## A scripted duel rendered offline (2026-12-23)

`sound_board duel DIR`: 24 s of commands from the director, mixed 16 ms at a time.

- Rendered in 217 ms. Peak 0.731, no sample outside [-1, 1]. Peak second by second from 0.128 (the slow final blow) to 0.731 (the parry).
- With `parry.wav` in a user folder: "1 sounds from the user's folder".
- Picture (level over a log-frequency spectrogram): docs/evidence/ui/duel_sound.png. The swings, the ringing parry, the drums while blows fall, the hush from 16 s to 18.5 s and the closing notes show in it.

Nobody has listened to it: the numbers and the picture are all the evidence there is.
