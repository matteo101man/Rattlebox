# Rattlebox documents

## Set up

1. Get x86-64 with AVX2, 16 GiB of memory and Ubuntu 24.04. On Windows, use WSL2:
   `wsl --install -d Ubuntu-24.04 --name Rattlebox`
2. Get this repository.
3. Run `tools\setup.bat` in Windows, or `bash tools/setup.sh` in Ubuntu.
4. Start the example: `bash tools/wsl.sh tools/run_game.sh hello`

The setup script installs packages and Bazel, gets Rattle at commit `3237c1496`, installs the compiler and
builds the example. You can run it again at any time.

The compiler is a prebuilt binary from a third party. The script checks its SHA-256 sum. It also runs
`gh attestation verify` if `gh` is installed and signed in. If not, the script says that it skipped this check.
Use `--bootstrap` to build the compiler from source. That needs 32 GiB of memory and some hours.
Stage 0 alone took 17 minutes on the first machine.

## Index

| Document | Content |
|---|---|
| [../AGENTS.md](../AGENTS.md) | rules, layout, commands, how to add things, traps |
| [ARCHITECTURE.md](ARCHITECTURE.md) | binding rules and design |
| [PLATFORMS.md](PLATFORMS.md) | what runs where, and what was not tested |
| [BEVY_COMPARISON.md](BEVY_COMPARISON.md) | Rattlebox against Bevy, and the purpose of a Rattle engine |
| [STATUS.md](STATUS.md) | comparison with Bevy, crate by crate |
| [PROOFS.md](PROOFS.md) | what is proved, and the trusted base |
| [BEVY_TO_RATTLEBOX.md](BEVY_TO_RATTLEBOX.md) | Bevy code and the Rattlebox equivalent |
| [HOW_IT_WAS_BUILT.md](HOW_IT_WAS_BUILT.md) | the process as a recipe |

## Guides

| Guide | Subject |
|---|---|
| [start](guide/start.md) | your first game |
| [ecs](guide/ecs.md) | entities, systems, the app loop |
| [crates](guide/crates.md) | the other crates |
| [assets](guide/assets.md) | models, images, sounds |
| [rendering](guide/rendering.md) | the renderer |
| [gameplay](guide/gameplay.md) | physics and combat |
| [audio](guide/audio.md) | sound |
| [ui](guide/ui.md), [ui-draw](guide/ui-draw.md) | user interface |
| [sprites](guide/sprites.md) | 2D |
| [own-characters](guide/own-characters.md) | use your own characters |

## Other folders

| Folder | Content |
|---|---|
| `evidence/` | commands, outputs and pictures |
| `parity/` | one table for each crate |
| `kb/` | facts about Rattle and Bevy |
| `images/` | pictures |
