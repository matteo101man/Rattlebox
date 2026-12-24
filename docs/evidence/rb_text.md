# rb_text: mutation checks

Date: 2026-12-23. The body below was broken on purpose (the width check ignores the block's width) in the agent workspace `~/rb/ws/ui`
and built there. The repository's source was not changed.

## What is proved

`atlas::shelf_place` gives only places that lie wholly inside the atlas.

## The wrong body is refused

```
$ sed -i 's/if x <= width - w {/if x <= width {/' rb_text/src/atlas.rt
34c34
<     if x <= width - w {
---
>     if x <= width {
$ bazel build //rb_text
ERROR: ~/rb/ws/ui/rb_text/BUILD.bazel:3:15: Checking the theorem of //rb_text:rb_text.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule target //rb_t

Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `atlas-shelf_place` has goals that its tactic doesn't prove
  --> rb_text/src/atlas.rt:26:1
   |
26 | pub fn shelf_place(x: u32, y: u32, shelf: u32, w: u32, h: u32, width: u32, height: u32) -> Option<Place>
   | ^
--
    goal returns-then-y-height-clause-inside, line 36 : ⟦(p : _) → result ≡ Some p → (p.x + w ≤ width) × (p.y + h ≤ height)⟧ where x = args.x, y = args.y, w = args.w, h = args.h, width 
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Prim.Native.Nat.◌≤◌ (Prim.Native.Nat.◌+◌ p.x known.args.w) known.args.width`, at `known.args.width` = `1`, `known.args.w`
      -- `p.x` = `1`, `known.args.x` = `1`, `known.args.y` = `0`, `known.args.height` = `0`, `known.args.h` = `0`, `Prim.Native.Nat.◌-◌ known.args.height known.args.h` = `0`, `known.args.shelf` = 
    if a goal is false, fix the code, its contract or an invariant
```
