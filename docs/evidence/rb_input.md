# rb_input: mutation checks

Date: 2026-12-23. The body below was broken on purpose (a key release decodes as a press) in the agent workspace `~/rb/ws/ui`
and built there. The repository's source was not changed.

## What is proved

`record::Input` survives its wire form: `through_the_wire(input)` is `Some(input)`.

## The wrong body is refused

```
$ sed -i 's/2 => Some(Input::Up(w.code)),/2 => Some(Input::Down(w.code)),/' rb_input/src/event.rt
103c103
<         2 => Some(Input::Up(w.code)),
---
>         2 => Some(Input::Down(w.code)),
$ bazel build //rb_input
ERROR: ~/rb/ws/ui/rb_input/BUILD.bazel:3:15: Checking the theorem of //rb_input:rb_input.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule target //r

Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `event-decode` has goals that its tactic doesn't prove
  --> rb_input/src/event.rt:91:1
   |
91 | pub fn decode(w: Wire) -> Option<Input>
   | ^
--
    goal returns-clause-up, line 110 : ⟦w.kind ≡ 2 → result ≡ Some (types.event-Input.Up w.code)⟧ where w = args.w, result = match-kind.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `std.Path.◌≡◌ known.match-kind.value (std.Option.some (Rattle.rb_input.types.Up known.args.w.code))`, at `known.match-kind.val
      -- = `std.Option.some (Rattle.rb_input.types.Down 0)`, `known.args.w.code` = `0`, `known.args.w.kind` = `2`, `known.args.w.x` = `RattleIntegers.Integer.pos 0`, `known.args.w.y` = `RattleIntegers
      -- `RattleIntegers.Integer.positive_part known.args.w.y` = `0`
```

## Mutation refused (2026-12-23)

```
$ sed -i 's/if v < dead { 0 } else { v.min(1000) }/if v < dead { 0 } else { v + 1 }/' rb_input/src/gamepad.rt
35c35
<     if v < dead { 0 } else { v.min(1000) }
---
>     if v < dead { 0 } else { v + 1 }
$ bazel build //rb_input
ERROR: ~/rb/ws/ui/rb_input/BUILD.bazel:3:15: Checking the theorem of //rb_input:rb_input.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule target //r

error: `gamepad-deflection` has goals that its tactic doesn't prove
  --> rb_input/src/gamepad.rt:31:1
   |
31 | pub fn deflection(raw: u32, dead: u32) -> u32
   | ^
--
    goal returns-clause-bounded, line 35 : ⟦result ≤ 1000⟧ where result = if-v-dead.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.rb_input.contracts.gamepad-deflection-ensures-bounded {𝓁} record {} known.this-call known.args.raw known.args.dead known.
      -- at `known.if-v-dead.value` = `1001`, `known.args.raw` = `32767`, `known.min.result` = `32767`, `known.saturating_mul.result` = `32767000`, `known.v.result` = `1000`, `Prim.Native.Nat.◌/◌ 
      -- = `32767000`, `known.args.dead` = `0`, `Prim.Native.Nat.◌%◌ known.saturating_mul.result 32767` = `0`
```
