# Start a game

The crate `rb` gives all engine crates and `DefaultPlugins`. A game needs only this crate and `std`.

## Run the first example

Run these commands from the repository root. On Windows, use Git Bash.

```
bash tools/wsl.sh tools/agent_build.sh game build //examples/hello //rb_gpu_host </dev/null
bash tools/wsl.sh tools/run_game.sh hello
```

`rb_gpu_host` is a separate program. It holds all the OpenGL code. The game talks to it over a unix socket.
`run_game.sh` starts both. The picture of the example is `docs/evidence/hello.png`.

## The parts of a game

Read `engine/examples/hello/src/main.rt`. It has these parts.

1. A `world!` with the resources `time` and `engine`.
2. `timed_world!` and `has_engine!` for that world.
3. A `setup` system that makes models with `engine.model`.
4. A system that draws with `engine.draw` and writes text with `engine.write`.
5. A `main` that opens the engine, adds `DefaultPlugins` and calls `rb::run`.

| Call | What it does |
|---|---|
| `engine.model(mesh, color, roughness, metallic)` | sends a mesh to the GPU |
| `engine.draw(model, transform)` | draws it in this frame |
| `engine.light(light)` | adds a light to this frame |
| `engine.write(x, y, size, color, text)` | writes a line of text in this frame |
| `engine.input` | the keys and the mouse |
| `engine.play(sfx)` | plays a built-in sound |
| `engine.camera` | stays until you change it |

The options of each game are `--frames N`, `--capture FILE.ppm` and `--mute`.

## Make your own game

Copy the starter project. See `engine/examples/template/README.md`.

## Limits

`DefaultPlugins` has no retained UI tree, no gamepad and no 2D sprites. Use `rb::ui` and `rb::sprite` yourself.
