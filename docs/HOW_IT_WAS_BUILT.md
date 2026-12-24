# How Rattlebox was built

This page gives the process as a recipe. You can use it again with a different language model, a different
engine or a different language. The prompts are starting points. Replace the words in capital letters.

Rattlebox was built by language model agents, with one person who set the goal and made the decisions.
One agent coordinated. It gave each author a set of crates and reviewed the results.

## The steps

| Step | Result | Rattlebox example |
|---|---|---|
| 1. Research | facts about the language and the source design | `docs/kb/` |
| 2. Pilot | the smallest program that uses each risky part | `engine/pilot_window`, `engine/pilot_gpu` |
| 3. Rules and contracts | binding rules, shared data types, what to prove | `docs/ARCHITECTURE.md`, `engine/rb_data` |
| 4. One author for each crate | work in parallel with no conflicts | section 2 of `AGENTS.md` |
| 5. Evidence | each claim has a command and its output | `docs/evidence/` |
| 6. Mutation checks | proof that each contract can fail | `docs/evidence/rb_*.md` |
| 7. Review by rerun | the reviewer runs the commands again | section "Review" below |

## 1. Research

Do this before you write code. Make one document for each question.
Make the agent mark what it read, what it inferred and what it ran.

```
Read the LANGUAGE repository at PATH. Write docs/kb/LANGUAGE.md for a person who will write a game engine.
Cover: build rules, module layout, numbers, collections, IO, what needs a proof, and the usual errors.
Label each item [read] (taken from a file, name it), [inferred] or [ran]. Do not show untested code as tested.
```

```
Read the SOURCE ENGINE at PATH, commit COMMIT. Write docs/kb/parity-map.md: one row for each module with
its size, its purpose, and PORT, ADAPT or N/A with a reason. Name the parts that come from other libraries.
Do not claim that anything is ported.
```

## 2. Pilot

Write a list of open questions from the research. Then answer each question with a program that runs.
The pilot found, for example, that proof time was not the problem and that the GPU needed a second process.

```
Here are the open questions: LIST. For each one, write the smallest program in this repository that answers it.
Build it with proofs on. Record the answer, the command and the output. Put every fact that surprised you in
docs/kb/lessons.md with a snippet that compiled. Do not start the engine.
```

## 3. Rules and contracts

Write the rules before the authors start. A rule that a script can check is better than a rule in text.
`tools/audit.sh` checks the language rules. Put the data types that crates share in one crate (`rb_data`).
State the properties to prove as targets, not as results.

```
From docs/kb, write docs/ARCHITECTURE.md: binding rules, the crates in dependency order, the shared types,
and the properties to prove. Write each property so that a wrong implementation breaks it.
Then write tools/audit.sh, which fails on each rule that a text check can find.
```

## 4. One author for each crate

Each author owns a set of crates and a build workspace. Authors never edit the crates of others.
Each author writes new facts in its own file in `docs/kb/lessons.d/`.

```
You own the crates LIST. Read AGENTS.md and obey it. Your build workspace is NAME.
For each crate: code, known-answer tests, at least one functional contract, a mutation check, evidence in
docs/evidence/CRATE.md and parity rows in docs/parity/CRATE.md ("done" needs a test).
Do not edit other crates. Ask if the shared types must change.
When you finish, report what is proved, what is tested, what ran and what is missing.
Do not report anything that you did not see run.
```

## 5. Evidence

A claim without a command is not a claim. Keep the command, the date and the important output.
Keep pictures from real runs. Make documents from source where you can, and add a `--check` option:

| Script | It checks that |
|---|---|
| `tools/list_contracts.sh --check` | the list of contracts agrees with the source |
| `tools/parity_count.py --check` | the counts agree with the parity tables |
| `tools/doc_snippets.py --check` | the code in the guides agrees with code that builds |

## 6. Mutation checks

A proof of a weak statement says little. For each important contract, break the body and build.
The build must refuse it. If it accepts the wrong body, the contract is too weak.

```
For each contract in CRATE: change the body to a plausible wrong body. Do not change the contract.
Build. Record the change and whether the build refused it. Restore the source.
If the build accepted a wrong body, make the contract stronger or report the gap.
```

## 7. Review by rerun

The coordinator does not trust a report. It runs the important commands again, and it looks at the pictures.

```
Here is a report from an author: REPORT. Do not accept it on its words. Run its test commands again, run
the programs, open the captured pictures, and repeat two of its mutation checks. List each claim that you
could not confirm.
```

## What we learned about the process

- Give each author a separate build workspace. Two builds in one folder delete each other's sources.
- Do the GPU question first. It changed the structure of the whole program.
- Ask for "what is missing" in each report. It makes the reports honest and the next task clear.
- Contracts on small helper functions make the proofs of their callers easy.
- Keep the compiler fixed at one commit. Record where its binary came from.
