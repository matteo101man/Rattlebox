# rb_audio: mutation checks

Date: 2026-12-23. The body below was broken on purpose (the upper clamp is one step above 1.0) in the agent workspace `~/rb/ws/ui`
and built there. The repository's source was not changed.

## What is proved

`limit::safe_bits` gives bits of a number in [-1, 1] for every input, NaN and infinity included; `Mixer::render` keeps the output in that range.

## The wrong body is refused

```
$ sed -i 's/        0x3f80_0000$/        0x3f80_0001/' rb_audio/src/limit.rt
16c16
<         0x3f80_0000
---
>         0x3f80_0001
$ bazel build //rb_audio
ERROR: ~/rb/ws/ui/rb_audio/BUILD.bazel:3:15: Checking the theorem of //rb_audio:rb_audio.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule target //r

Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `limit-safe_bits` has goals that its tactic doesn't prove
 --> rb_audio/src/limit.rt:8:1
  |
8 | pub fn safe_bits(bits: u32) -> u32
  | ^
--
    goal returns, line 21 : ⟦specs.InRange result⟧ where result = if-bits-le1065353216.value
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
```
