# Rattlebox: instructions for agents and people

Rattlebox is a game engine in the Rattle language. Its design follows Bevy. It is not a complete port.
This file is the start point. Obey it.

## 1. Read in this order

1. This file.
2. `docs/ARCHITECTURE.md`. Section 1 contains binding rules.
3. `docs/kb/lessons.md` and `docs/kb/lessons.d/`. These facts come from code that built.
4. `docs/kb/rattle-language.md` and `docs/kb/rattle-std-os.md`. Some text there was not compiled.
5. `docs/kb/bevy-parity.md`, for your area only.

`docs/README.md` lists all documents.

## 2. Rules

1. Write plain Rattle (`.rt`) only. Do not add Rust, C or C++ source.
2. Use `extern`, `cc_deps` and axioms only in `rb_gl`. Only `rb_gpu_host` can depend on `rb_gl`.
3. Build with proofs. Use `proved = False` only in a target with a name that ends in `.fast`.
4. Do not remove a contract, add an axiom or stop a proof to make a build pass.
5. Do not put private assets, or files made from them, in git. `assets_private/` stays private.
6. Do not copy text or data from commercial games.
7. Copy the design of Bevy, not its text. If you translate a file closely, add it to `NOTICE`.
8. Claim only what you saw a command show. Name the command.
9. Say "proved free of undefined behaviour, given Rattle's trusted base". Do not say "bug free".
10. Write documents in ASD-STE100 style: short sentences, active voice, one instruction in each sentence.

### When more than one author works

- One author owns one crate. Do not edit the crate of a different author.
- `engine/rb_data` is the shared contract. Ask before you change it.
- If you need something that does not exist, use the `rb_data` types and a small local fixture.
- Each author uses a separate build workspace (the `NAME` in the commands).
- Stop only the processes that you started. Do not run `wsl --shutdown` or `wsl --terminate`.
- Do not change the Rattle checkout.
- Do not commit or download unless the person in charge asks.
- Put temporary files outside the repository.
- At the end, say what is proved, what is tested, what ran and what is missing.

## 3. Layout

| Path | Content |
|---|---|
| `engine/` | the Bazel module: one folder for each crate |
| `engine/examples/` | games and tools that use the crates |
| `tools/` | setup, build, run and check scripts |
| `assets/` | original assets that you can publish |
| `docs/` | architecture, guides, status, proofs, evidence, knowledge base |
| `third_party/` | local reference clones, not in git |

A crate has `BUILD.bazel`, `src/lib.rt`, `specs/` and `proofs/`. The rule name is the folder name.
`docs/guide/crates.md` describes the crates. `docs/ARCHITECTURE.md` section 5 gives their order.

## 4. Commands

Set up one time (`docs/README.md` has the details):

```
bash tools/setup.sh              # in Ubuntu 24.04
tools\setup.bat                  # in Windows
```

Run these from the repository root. On Windows, use Git Bash. On Linux, the same commands work.

```
bash tools/wsl.sh tools/agent_build.sh NAME build //rb_math </dev/null
bash tools/wsl.sh tools/agent_build.sh NAME test //rb_math:rb_math_test </dev/null
bash tools/wsl.sh tools/agent_build.sh NAME test //... </dev/null
bash tools/wsl.sh tools/agent_build.sh game build //rb_gpu_host //examples/hello </dev/null
bash tools/wsl.sh tools/run_game.sh hello
bash tools/audit.sh
bash tools/check_public.sh
bash tools/list_contracts.sh --check
python tools/parity_count.py --check
python tools/doc_snippets.py --check
```

- The script copies `engine/` to `~/rb/ws/NAME` in Linux and runs Bazel there. Do not edit that copy.
- The log is `~/rb/ws/NAME.log`.
- Set `RB_JOBS` to change the number of Bazel jobs. The default is 3.
- Run a command that takes more than 2 minutes in the background.
- Give each `wsl.exe` command an input, for example `</dev/null`.

## 5. How to add things

### A crate

1. Make `engine/NAME/` with `BUILD.bazel`, `src/lib.rt`, `specs/Lib.antt` and `proofs/Lib.antt`.
2. Copy the three build and proof files from `engine/rb_random`, then change the names.
3. Put `#![targets("x86_64-linux")]` at the top of `src/lib.rt`.
4. Put `#![never_panics]` there too if the crate does no IO.
5. Add a `rattle_test` with tests that compare to known answers.
6. Add one contract or more, then do the mutation check.
7. Add `docs/evidence/NAME.md` and `docs/parity/NAME.md`.
8. If games must see the crate, add it to `engine/rb/BUILD.bazel` and `engine/rb/src/lib.rt`.
9. Keep a source file near 1000 lines or less.

```python
load("@rattle//bazel:rules.bzl", "rattle_library", "rattle_test")

rattle_library(
    name = "rb_name",
    visibility = ["//visibility:public"],
    deps = ["@rattle//library/std"],
)

rattle_test(
    name = "rb_name_test",
    size = "small",
    crate = ":rb_name",
)
```

### A component, resource or message

1. Declare your own type. Derive `Drop` (and `Clone, Copy` if possible).
2. Add one line in the `world!` macro, under `components`, `resources` or `messages`.
3. Use one type for one column. Two components cannot have the same type.

### A system

1. Write `fn my_system(world: &mut World)`.
2. Read and write with `query!`.
3. Add it with `app.add(Stage::Update, system(my_system))`.
4. A system that does IO is `#[unconfined]` and `#[partial]`. Add it with `app.add_system`.

`engine/examples/template/src/main.rt` and `docs/guide/ecs.md` show complete code.

### A shader

1. Put the GLSL file in `engine/rb_pbr/src/shaders/` (or the `shaders/` folder of its crate).
2. Include it with `include_str!`. `include_str!` reads only files below `src/`.
3. The crate that draws sends the text to `rb_gpu_host`. See how `rb_pbr/src/lib.rt` uses its constants.
4. The GPU compiles the text when the program runs. No proof covers a shader.
5. Run the program and look at a captured frame.

### An asset

Obey `docs/guide/assets.md`. Put only files that you can publish in `assets/`.
Keep the script or the source that made the file. `bash tools/check_public.sh` refuses audio files
that are not in `tools/audio_made_here.txt`, the list of files that our code made.

### A contract

1. Write `ensures name { ... }` or `requires` on the function.
2. Build. If a goal stays open, read section 6.
3. Break the body on purpose. Build again. The build must refuse it.
4. Restore the body. Put the command and the result in `docs/evidence/CRATE.md`.
5. Add a note for the contract in `tools/contract_notes.tsv`, then run `bash tools/list_contracts.sh`.

```rattle
pub fn draw_fits(count: u32, indices: u32, greatest: u32, vertices: u32) -> bool
    ensures { result ≡ true → (count ≤ indices) × (greatest < vertices) }
{
    if count <= indices { greatest < vertices } else { false }
}
```

A contract that the body cannot fail has no value. The mutation check finds such a contract.

## 6. How to read an open goal

The build prints a block such as this one (from `docs/evidence/mutation_refused.txt`):

```
error: `validate-draw_fits` has goals that its tactic doesn't prove
  --> rb_gpu/src/validate.rt:41:1
    goal returns, line 44 : ⟦result ≡ true → (count ≤ indices) × (greatest < vertices)⟧
      where ... result = leb args.count args.indices
      -- The hypotheses hold, and the goal fails, where it asks for `greatest < vertices`,
         at `greatest` = `0`, `vertices` = `0`
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/
```

1. The first line names the function. The second line gives the file.
2. `goal` names the clause or the loop: `returns` is a postcondition, `loop-..` is an invariant.
3. `where` shows what the checker knows about each name.
4. A counterexample means that the statement is false. Correct the code or the contract.
5. A result with no fact (`x = { result : T; }`) means that a called function has no contract. Add `ensures` to it.
6. An invariant goal goes in `proofs/Invariants.antt`. `docs/kb/lessons.md` section 5 has an example.
7. Other goals go in `proofs/Lib.antt`, in the form that the message shows.

## 7. The 20 traps

1. A callee without `ensures` tells its caller nothing.
2. `MaybeNan::new(x)` picks `f64`. Write `MaybeNan::<f32>::new(x)`.
3. Operators on bare `f32` owe a no-NaN goal. Use SIMD lanes or `MaybeNan<f32>`.
4. A parameter or local with the name `length` hides the `length` of the proof language.
5. Under `#![never_panics]`, a test with `assert!` needs `panics_only_if { ⊤ }`. `#[partial]` is not enough.
6. A `never_panics` crate can call only functions that also promise it.
7. A struct needs `Drop` or `Copy`, or each `?` near it is refused.
8. Indexing owes a bound. Use `get`, a mask, or a test of the length.
9. `as` binds tighter than `&`. Write `((x & 0xffff) as u32)`.
10. `i32 as u32`, and integer to float casts, owe goals or do not exist. See `lessons.d`.
11. Tests and binaries also owe overflow goals. Use `saturating_add` and similar.
12. `ghost` is a keyword in `.rt`, and `data` is one in proof clauses.
13. A clause takes `a ≡ b`, not `==`. It has no `≠` and no `∧`. Write one clause for each case.
14. `specs/Lib.antt` needs both `pub mod X` and `pub from X use *`.
15. An invariant with `length` of a `Vec<T>` field in a generic struct asks for parametricity. Move it to a
    non-generic inner struct.
16. `include_str!` reads only inside `src/`.
17. `extern crate self as name;` fails the audit. Write `use crate as name;`.
18. Two targets cannot give crates with the same name. This includes crates of Rattle's examples.
19. A build that fails leaves the old program in `bazel-bin`. Look at the exit code.
20. `wsl.exe` reads the input of the calling shell. Without `</dev/null`, later commands can vanish.
    From Git Bash, Linux paths also need `MSYS_NO_PATHCONV=1`.
