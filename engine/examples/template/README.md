# Starter game

Move the box with W, A, S and D or with the arrow keys. Collect the balls. Escape ends the game.

## Make your game from it

Run these commands in Linux (on Windows, in the WSL distribution), from the repository root.

```
bash tools/agent_build.sh game build //rb_gpu_host </dev/null   # makes the workspace ~/rb/ws/game
bash tools/new_game.sh ~/rb/ws/game mygame                      # makes ~/rb/ws/game/games/mygame
(cd ~/rb/ws/game && bazel build //games/mygame)
bash tools/run_game.sh games/mygame
```

`tools/agent_build.sh` copies `engine/` over a workspace and deletes other files.
To keep your game, keep a copy of it in the repository.

## What is in it

| File | Content |
|---|---|
| `BUILD.bazel` | one program that depends on `//rb` |
| `src/main.rt` | the components, the world and three systems |
| `specs/`, `proofs/` | empty modules for your contracts and proofs |

The program needs a running `rb_gpu_host`. `tools/run_game.sh` starts it.
