# Rattlebox and Bevy

This page compares Rattlebox with Bevy in Rust. It also gives an opinion on the purpose of a Rattle engine.
The data is from 2026-12-23. [STATUS.md](STATUS.md) has the comparison for each crate.

## Short answer

Use Bevy to make and ship a game. Bevy does more, runs on more systems, and has many users.

Rattle has a purpose in a game engine, but the purpose is narrow: **code that must be correct, and code that nobody
reads line by line.** The best use now is a proved core for rules, saved data and network input.
A full Rattle engine is an experiment. It shows that the method works for a complete 3D game.

## Side by side

| Subject | Bevy 0.20 | Rattlebox |
|---|---|---|
| Purpose | a general game engine | an experiment with one 3D game and some small examples |
| Features | the reference | 0 of 67 crates complete, 52 partial, 5 missing, 10 not applicable |
| Systems | Windows, macOS, Linux, web, iOS, Android | x86-64 Linux; Windows only through WSL2 |
| Graphics | `wgpu`: Vulkan, Metal, DirectX 12, WebGPU | OpenGL 4.6 in a second process |
| Libraries | all of crates.io | the Rattle `std` and this repository |
| Users | many, with books, plugins and shipped games | almost none |
| Language state | Rust is stable | Rattle is a research preview, and its authors do not maintain it |
| Memory safety | the Rust compiler checks safe code; people review `unsafe` code | the build proves the program free of undefined behaviour, given Rattle's trusted base |
| Rules of the game | tests | tests, and contracts that the build proves |

## Safety

Safe Rust is already memory safe. Thus, for usual game code, Rattle does not remove a frequent problem.
The difference is in the parts below the game code.

- The source of the 68 `bevy_*` packages of version 0.20.1 has about 2,700 lines with the word `unsafe`.
  About 2,300 of them are in `bevy_ecs`. This is a text count. It does not mean that these lines are wrong.
  The Rust compiler cannot check these lines. The Bevy authors review them and test them.
- `rb_ecs` has no `unsafe` code. In Rattlebox, only `rb_gl` has it.
- The game process has a full verdict: a theorem about the executable file, with no added assumptions.
- `rb_gpu_host` has a conditional verdict. It assumes 87 foreign contracts for OpenGL and X11.

No proof covers the GPU driver, the shaders, or the look and the balance of the game.
[PROOFS.md](PROOFS.md) lists all that you must trust.

## Rules that the build proves

This is the largest difference. In Rust you write a test for some cases. In Rattle a contract covers all cases.
These contracts are in the samurai game and its crates:

- A dead fighter never strikes and never starts an action.
- A wound never raises health.
- One swing harms an opponent once at most.
- A stale entity handle is never alive.
- A message cursor never goes back, so it never reads the same message two times.

The build refuses a change that breaks one of these rules. You do not need a test that finds the case.
A contract says only what it says. An incomplete contract permits a bug.

## Speed

Both engines ran the same ECS work on the same computer. Each number is nanoseconds for one entity, for 100,000
entities. Lower is better. [The method and all numbers](evidence/bevy_ecs_bench.md) are in a different file.

| Work | Bevy | Rattlebox | Faster |
|---|---|---|---|
| Change one component, read one component | 1.8 | 5.2 | Bevy, 2.9 times |
| Changed filter, no match | 0.4 | 2.0 | Bevy, 5 times |
| Change one component only | 0.8 | 0.6 | almost equal |
| Spawn with two components | 71 | 31 | Rattlebox, 2.3 times |
| Add a component | 92 | 10 | Rattlebox, 9 times |
| Remove a component | 61 | 8 | Rattlebox, 8 times |
| Add a component with commands | 46 | 31 | Rattlebox, 1.5 times |
| Remove an entity | 45 | 41 | almost equal |

Do not read this table as "Rattle is faster" or "Rust is faster". The two ECS designs are different.
Bevy keeps the components of similar entities together, so it iterates fast. Rattlebox keeps one list for each
component, so it adds and removes components fast. Most games iterate more than they add and remove.
Bevy ran on Windows and Rattlebox in WSL2. The memory allocators are thus also different, and this can change
the numbers for spawn, add and remove.

We did not compare the renderers. Bevy has a more advanced renderer, and it can use more than one thread.

## Work for the developer

| Subject | Bevy | Rattlebox |
|---|---|---|
| Build after a change to the game | not measured | 17 seconds, with all proofs |
| Build from zero | not measured | 10.6 minutes with 14 jobs, with all proofs |
| Errors | the Rust compiler | the same type of errors, and also proof goals that you must complete |
| Skills | Rust | Rust ideas, contracts, and some proof work |
| Tools | rust-analyzer, debuggers, profilers | few |

## What a Rattle engine can give

1. **Rules that cannot break.** This is important for game economy, ranked play, saved data and turn rules.
2. **Safe input from other persons.** Files, mods and network packets are the usual way to attack a game.
   A proved parser has no undefined behaviour for any input.
3. **Guard rails for AI code.** An AI can write code faster than a person can read it. A person can read the
   contracts, and the build checks the code. AI agents wrote most of this engine, and the build refused many of
   their errors. This is probably the best reason for Rattle.
4. **Engine internals without trust in `unsafe` code.** An ECS, an allocator or a job system can be fast and proved.
5. **A small list of things to trust.** You can read the list. Most engines do not have such a list.

## What it does not give

- It does not make a game fun, good or complete.
- It does not make a game faster by itself.
- It does not find an error in a rule that you did not write as a contract.
- It does not protect you from an error in the GPU driver or in the Rattle checker.

## Outlook

| Question | Opinion |
|---|---|
| Can Rattlebox replace Bevy? | No. The distance is years of work by many persons, and Rattle has no maintained release |
| Is a Rattle engine useful now? | Yes, for research, and as an example of a large proved program |
| Is there a better plan than a full engine? | Yes. Keep Bevy for windows, graphics and tools. Write the critical core in Rattle |
| What must change first? | A maintained Rattle, support for Windows and macOS, more libraries, and better tools |

The two-process design of Rattlebox is an example of the better plan. The proved process has the rules, and the other
process has the graphics. The other process can be a Bevy program. This is an idea: we did not test it.

If AI continues to write more code, the value of Rattle increases. If people write and read all the code, Rust and
Bevy with good tests are sufficient for most games.
