# rb_platform: mutation checks

Date: 2026-12-23. The body below was broken on purpose (put_u8 writes a second byte) in the agent workspace `~/rb/ws/ui`
and built there. The repository's source was not changed.

## What is proved

`wire::put_u8`, `put_u16`, ... : each request writer adds exactly the bytes its contract states.

## The wrong body is refused

```
$ sed -i '0,/    out.push(value);/s//    out.push(value);\n    out.push(0);/' rb_platform/src/wire.rt
8a9
>     out.push(0);
$ bazel build //rb_platform
ERROR: ~/rb/ws/ui/rb_platform/BUILD.bazel:3:15: Checking the theorem of //rb_platform:rb_platform.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule t

Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `wire-put_u8` has goals that its tactic doesn't prove
 --> rb_platform/src/wire.rt:5:1
  |
5 | pub fn put_u8(out: &mut Vec<u8>, value: u8)
  | ^
--
    goal returns, line 9 : ⟦length out.new ≡ length out.old + 1⟧ where out = args.out
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
```

## Clipboard and cursors, live on WSLg (2026-12-23)

`ui_gallery check` printed `pasted 19 bytes, the same as offered: true` (one window offers, a second pastes), then
`four cursor shapes set`, and no X error.

## Mutation refused (2026-12-23)

```
$ sed -i '0,/    put_u16(out, 4);\n/s//&/; /pub fn set_selection_owner/,/^}/ s/    put_u32(out, 0);/    put_u16(out, 0);/' rb_platform/src/wire.rt
387c387
<     put_u32(out, 0);
---
>     put_u16(out, 0);
$ bazel build //rb_platform
ERROR: ~/rb/ws/ui/rb_platform/BUILD.bazel:3:15: Checking the theorem of //rb_platform:rb_platform.tests failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _library rule t

error: `wire-set_selection_owner` has goals that its tactic doesn't prove
   --> rb_platform/src/wire.rt:379:1
    |
379 | pub fn set_selection_owner(out: &mut Vec<u8>, window: u32, selection: u32)
    | ^
--
    goal returns, line 387 : ⟦length out.new ≡ length out.old + 16⟧ where out = args.out
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
```
