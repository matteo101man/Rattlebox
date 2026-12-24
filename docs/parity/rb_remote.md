# rb_remote

| Bevy feature | status | where | note |
|---|---|---|---|
| List entities, read and change components from outside | partial | src/lib.rt | unix socket only, off by default; tests list_get_and_set, over_a_real_socket |
| Command-line client | done | ../examples/remote_cli | run against a live demo world; docs/guide/remote.md |
| HTTP transport, watching, spawn and despawn, custom methods | missing | | |
