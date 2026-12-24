# rb_pick: mutation checks

Date: 2026-12-23. The body below was broken on purpose (the last bounds check is removed) in the agent workspace `~/rb/ws/ui`
and built there. The repository's source was not changed.

## What is proved

`closest` gives only an index into its list. The ray tests themselves are tested, not proved.

## The wrong body is refused

```
$ sed -i 's/Some(k) => if k < hits.len() { Some(k) } else { None },/Some(k) => Some(k),\n        /; s/let mut i: usize = 0;\n    while i < hits.len()/&/' rb_pick/src/lib.rt
197c197,198
<         Some(k) => if k < hits.len() { Some(k) } else { None },
---
>         Some(k) => Some(k),
>         
$ bazel build //rb_pick
ERROR: ~/rb/ws/ui/rb_pick/BUILD.bazel:3:15: Checking the theorem of //rb_pick:rb_pick.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule target //rb_p

Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `closest` has goals that its tactic doesn't prove
   --> rb_pick/src/lib.rt:180:1
    |
180 | pub fn closest(hits: &[Option<f32>]) -> Option<usize>
    | ^
--
    goal returns-clause-inside, line 200 : ⟦(d : ℕ) → result ≡ Some d → d < length hits.now⟧ where hits = args.hits, result = match-best.value
    give those in proofs/Invariants.antt, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod invariants ⦃this_target : ThisTarget⦄ where
      from Rattle.rb_pick.crate.given use closest-given
```
