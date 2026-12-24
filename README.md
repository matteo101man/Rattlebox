<p align="center"><img src="assets/icon/rattlebox-256.png" width="140" alt="Rattlebox icon"></p>

# Rattlebox

Rattlebox is a game engine in [Rattle](https://github.com/anthropics/rattle), a language that proves its programs.
The design comes from [Bevy](https://github.com/bevyengine/bevy).
A playable samurai duel shows the engine.

![The final blow of a duel](docs/images/duel_10-final-blow.png)

**Rattlebox is not a complete port of Bevy.** No Bevy crate is complete in Rattlebox.
[docs/STATUS.md](docs/STATUS.md) compares each of the 67 crates.

## What is true, and how to check it

| Statement | Check |
|---|---|
| The engine source is plain Rattle (`.rt`). It has no Rust, no C and no Rust dialect. The shaders are GLSL. | `bash tools/audit.sh` |
| The build checks the proofs of each crate. No target sets `proved = False`. | `bash tools/audit.sh`, then the build |
| The game process `samurai_duel` has a full verdict: no foreign code and no axioms. | [docs/PROOFS.md](docs/PROOFS.md) |
| The graphics host `rb_gpu_host` calls OpenGL, GLX and Xlib. Its verdict is **conditional** on axioms. No theorem covers its executable. | [the axiom list](docs/evidence/rb_gpu_host.verdict.axioms.txt) |
| If a contract is wrong, the build refuses the code. | the mutation logs in [docs/evidence](docs/evidence) |

"Proved" means: free of undefined behaviour, given the trusted base of Rattle.
It does **not** mean that Rattlebox has no bugs.
[docs/PROOFS.md](docs/PROOFS.md) lists each contract, and what the contract does not say.

The compiler is a prebuilt binary, made by the public workflow of another repository.
Its attestation is in [docs/evidence/compiler_attestation.txt](docs/evidence/compiler_attestation.txt).
We did not build a second copy to compare. `tools/setup.sh --bootstrap` builds the compiler from source. We did not test this option.

**The language bar of GitHub does not show Rattle**, because GitHub does not know this language yet. These are the counts:

| Language | Lines | Use |
|---|---|---|
| Rattle (`.rt`) | 60,060 | the engine, the games and the tests |
| Python | 8,107 | tools: Blender scripts that make the models, and text checks. The game does not use Python |
| AnTT (`.antt`) | 1,048 | proofs |
| GLSL | 773 | shaders |
| Shell | 659 | build and test scripts |

## Some of the proved rules

| Rule | Where |
|---|---|
| A handle of a removed entity never finds a different entity. | `rb_ecs` |
| A reader gets each message one time. | `rb_ecs` |
| A hit never increases health. | `rb_combat` |
| One swing damages a target one time at most. | `rb_combat` |
| A dead fighter does not act and does no damage. | `rb_combat` |
| A correct guard from the front takes no health damage. | `rb_combat` |
| In a model that the loader accepts, each index is in range. | `rb_asset` |
| A draw command that the host accepts uses only live resources. | `rb_gpu` |

## Play the duel

You need Windows with WSL2 and WSLg, and a GPU with OpenGL 4.6.
We tested one computer only: Windows 10, an RTX 3090 and an i9-10900KF. See [docs/PLATFORMS.md](docs/PLATFORMS.md).

1. Make the distribution: `wsl --install -d Ubuntu-24.04 --name Rattlebox`
2. Install the tools: `tools\setup.bat`
3. Start the game: `rattlebox.bat`

The first build checks the proofs of the language libraries and the engine.
On the test computer, all proofs and all 45 test targets took 11 minutes from zero, with 14 parallel jobs and the prebuilt compiler.
The default is 3 jobs, which takes longer. Set `RB_JOBS` to change it.

| Action | Key |
|---|---|
| Move, run | W A S D, Shift |
| Cut, heavy cut | left button, middle button |
| Guard, parry | right button (press it immediately before the hit) |
| Thrust, kick | E, F |
| Dodge | Space |
| Draw or sheathe | R |
| Pause | Esc |

| | |
|---|---|
| ![Title](docs/images/duel_01-title.png) | ![Sword drawn](docs/images/duel_05-stance.png) |
| ![A broken guard, with the word in the 3D scene](docs/images/duel_21-guard-broken.png) | ![After the last blow](docs/images/duel_16-fall.png) |
| ![Blades meet](docs/images/duel_06-clash.png) | ![Lantern Blocks](docs/images/blocks.png) |

The last picture is Lantern Blocks, a small 2D sample.

## Performance

<!-- performance -->
We measured the duel scene at High quality on one computer (RTX 3090, i9-10900KF, Windows 10, WSL 2.1.5).

| What we counted | 1920x1080 |
|---|---|
| Frames that the engine makes, no limit | 79 each second |
| Frames that the engine makes, limit of 60 | 57 to 59 each second |
| New frames in the X11 window, limit of 60 | 57 to 61 each second |
| New frames that Windows shows, limit of 60 | 55 to 58 each second (1600x900: 58 to 60) |

A few single frames take 40 to 100 ms. We did not find the cause.
If the window title shows "COPY MODE", WSLg did not get its shared memory. Then Windows showed only 11 to 29 frames each second.
`rattlebox.bat` finds this and restarts WSL, but only if no other distribution runs.
To correct it yourself, close your WSL programs, run `wsl --shutdown`, and start the game again.
[docs/guide/rendering.md](docs/guide/rendering.md) gives the method and the other numbers.
<!-- end performance -->

## A small program

`engine/examples/hello` draws a lit ring that turns, and a line of text. This is its main function:

```rattle
fn main() {
    let Some(engine) = Engine::open("hello", 1280, 720) else { std::process::exit(1) };
    let mut app = App::new(World::new(Time::new(), engine));
    DefaultPlugins.add_to(&mut app);
    app.add_system(Stage::Startup, setup);
    app.add(Stage::Update, system(draw));
    rb::run(app);
}
```

To make your own game, read [docs/guide/start.md](docs/guide/start.md).

## How it works

```
 samurai_duel (full verdict)                    rb_gpu_host (conditional verdict)
 +----------------------------+   commands      +-----------------------------+
 | ECS, combat, physics,      | -------------> | check each command          |
 | animation, audio, UI,      |  unix socket    | OpenGL 4.6 on the GPU       |
 | window (raw X11 protocol)  | <------------- | show the frame in the window|
 +----------------------------+   replies       +-----------------------------+
```

A pure Rattle program cannot call a graphics driver. Thus the engine uses two processes.
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) gives the reasons.

| Area | Crates |
|---|---|
| Core | `rb_ecs`, `rb_app`, `rb_tasks`, `rb_transform`, `rb_reflect`, `rb_scene`, `rb_settings` |
| Graphics | `rb_gpu`, `rb_gl`, `rb_gpu_host`, `rb_render`, `rb_pbr`, `rb_post`, `rb_sprite`, `rb_gizmos` |
| Assets | `rb_codec`, `rb_asset`, `rb_mesh` |
| Gameplay | `rb_anim`, `rb_physics`, `rb_physics2d`, `rb_destruct`, `rb_combat`, `rb_duel` |
| Interface | `rb_platform`, `rb_input`, `rb_audio`, `rb_text`, `rb_ui`, `rb_pick` |
| Math and tools | `rb_lanes`, `rb_math`, `rb_curve`, `rb_noise`, `rb_random`, `rb_bounds`, `rb_dev`, `rb_remote` |

## For language models and new authors

- [AGENTS.md](AGENTS.md): the rules, the commands and the usual errors. Read it first.
- [docs/HOW_IT_WAS_BUILT.md](docs/HOW_IT_WAS_BUILT.md): the process as a recipe, with prompts that you can use again.
- [docs/BEVY_COMPARISON.md](docs/BEVY_COMPARISON.md): Rattlebox against Bevy, measured speed, and an opinion on the purpose.
- [docs/BEVY_TO_RATTLEBOX.md](docs/BEVY_TO_RATTLEBOX.md): Bevy ideas and their Rattlebox equivalents.
- [docs/README.md](docs/README.md): the index of all documents.

AI agents wrote the code, the art and the documents. A person set the goal and made the decisions.

## Known problems

Read [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) before you use the engine.

## License

You can use Rattlebox under [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE), at your option.
[NOTICE](NOTICE) lists the work of other people.
Rattlebox is not a product of Anthropic or of the Bevy project.
