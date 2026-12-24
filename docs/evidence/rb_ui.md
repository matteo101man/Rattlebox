# rb_ui: mutation checks

Date: 2026-12-23. The body below was broken on purpose (the child keeps its own width) in the agent workspace `~/rb/ws/ui`
and built there. The repository's source was not changed.

## What is proved

`layout::clamp_into` puts the child inside the parent (four clauses); `layout` runs every node through it. Sizes are unsigned, so none is negative.

## The wrong body is refused

```
$ sed -i 's/let w = if child.w < room_w { child.w } else { room_w };/let w = child.w;/' rb_ui/src/layout.rt
43c43
<     let w = if child.w < room_w { child.w } else { room_w };
---
>     let w = child.w;
$ bazel build //rb_ui
ERROR: ~/rb/ws/ui/rb_ui/BUILD.bazel:3:15: Checking the theorem of //rb_ui:rb_ui.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule target //rb_ui:rb_u

Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `layout-clamp_into` has goals that its tactic doesn't prove
  --> rb_ui/src/layout.rt:31:1
   |
31 | pub fn clamp_into(child: Rect, parent: Rect) -> Rect
   | ^
--
    goal returns-clause-right, line 45 : ⟦result.x + result.w ≤ parent.x + parent.w⟧ where parent = args.parent, result = { x = if-x-x.x; y = if-y-y.y; w = args.child.w; h = if-h-room_h.h; }
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.rb_ui.contracts.layout-clamp_into-ensures-right {𝓁} record {} known.this-call known.args.child known.args.parent record {
      -- at `known.args.child.w` = `1`, `known.args.parent.x` = `1`, `known.args.parent.w` = `0`, `known.if-x-x.x` = `1`, `known.if-y-y.y` = `1`, `known.saturating_sub-room_h.result` = `1`, `known.sat
      -- = `1`, `known.args.parent.y` = `1`, `known.args.parent.h` = `1`, `Prim.Native.Nat.min (Prim.Native.Nat.◌+◌ known.args.parent.x known.args.parent.w) 4294967295` = `1`, and 7 more terms
```

## rb_ui ease: mutation refused (2026-12-23)

`Ease::Linear => t.saturating_add(1)` and `v.min(1000)` removed: "error: `anim-ease` has goals that its tactic doesn't prove".
