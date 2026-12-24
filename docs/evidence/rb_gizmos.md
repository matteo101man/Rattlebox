# rb_gizmos: mutation checks

Date: 2026-12-23. The body below was broken on purpose (a line is pushed twice) in the agent workspace `~/rb/ws/ui`
and built there. The repository's source was not changed.

## What is proved

`Gizmos::line` below 65536 lines adds exactly one.

## The wrong body is refused

```
$ sed -i 's/            self.lines.push(Line { a, b, color });/            self.lines.push(Line { a, b, color });\n            self.lines.push(Line { a, b, color });/' rb_gizmos/src/lib.rt
94a95
>             self.lines.push(Line { a, b, color });
$ bazel build //rb_gizmos
ERROR: ~/rb/ws/ui/rb_gizmos/BUILD.bazel:3:15: Checking the theorem of //rb_gizmos:rb_gizmos.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule target 

Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `impl-Gizmos-line` has goals that its tactic doesn't prove
  --> rb_gizmos/src/lib.rt:90:5
   |
90 |     pub fn line(&mut self, a: Vec3, b: Vec3, color: [u8; 4])
   |     ^
--
    goal returns-clause-kept, line 96 : ⟦length self.old.lines < 65536 → length self.new.lines ≡ length self.old.lines + 1⟧ where self = args.self
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
```
