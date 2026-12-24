# rb_remote: mutation checks

## the line buffer can pass its limit (2026-12-23)

Proved: `room` never lets a request line pass 65536 bytes.
In `engine/rb_remote/src/lib.rt`, `MAX_REQUEST - used } else { 0 }` became `MAX_REQUEST } else { 0 }`.
`bash tools/wsl.sh tools/agent_build.sh ecs build --jobs=3 //rb_remote` then fails. The source was restored.

```
error: `room` has goals that its tactic doesn't prove
    goal returns-clause-bounded, line 37 : ⟦used ≤ 65536 → used + result ≤ 65536⟧ where used = args.used, result = if-used-lt65536.value
error: `room` has goals that its tactic doesn't prove
bazel exit 1
```

## Live run (2026-12-23)

`remote_cli /tmp/ecs_r.sock serve 8` in the background, then `list`, `get 1`, `set 1 health now 77`, `get 1`.
The socket file had mode `srw-------`. The replies:

```
{"ok":true,"entities":[0,1]}
{"ok":true,"components":{"health":"now=40 poisoned=true"}}
{"ok":true}
{"ok":true,"components":{"health":"now=77 poisoned=true"}}
```
