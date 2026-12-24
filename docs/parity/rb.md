# rb

| Bevy feature | status | where | note |
|---|---|---|---|
| One crate that re-exports the engine | done | src/lib.rt | examples/hello and examples/template use only it |
| Default plugins | partial | src/engine.rt | window, input, assets, renderer, sound, text; not an `rb_app::Plugin`; no retained UI tree or gamepad is wired in |
