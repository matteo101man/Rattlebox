#!/usr/bin/env python3
"""Lists every functional contract of engine/ and writes the list into docs/PROOFS.md.

A contract is an `ensures`, `requires`, `ensures*` or `spec` clause, or a ghost type invariant.
The plain words come from tools/contract_notes.tsv. A contract with no note shows as NO NOTE.
"""
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
clause = re.compile(r"^\s*(?:(ensures\*?|requires)(?:\s+(\w+))?\s*\{|(spec)\s*\{|ghost\s+(\w+)\s*:\s*\{)")
item = re.compile(r"^\s*(?:pub(?:\([a-z]+\))?\s+)?(?:(?:const|unsafe)\s+)?(fn|struct)\s+(\w+)")


def contracts():
    for path in sorted((root / "engine").rglob("*.rt")):
        if any(part.startswith("bazel-") for part in path.parts):
            continue
        rel = path.relative_to(root / "engine").as_posix()
        owner = None
        found = {}
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("//"):
                continue
            head = item.match(line)
            if head:
                owner = (head.group(2), number)
            hit = clause.match(line)
            if hit and owner:
                kind = hit.group(1) or hit.group(3) or "invariant"
                name = hit.group(2) or hit.group(4)
                found.setdefault(owner, []).append(f"{kind} {name}" if name else kind)
        for (function, number), clauses in found.items():
            yield rel, number, function, clauses


def notes():
    table = {}
    for line in (root / "tools/contract_notes.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            path, function, says, not_says, mutant = line.split("\t")
            table[(path, function)] = (says, not_says, mutant)
    return table


def render():
    table, used = notes(), set()
    out, crate, functions, clauses_total, bare, mutated = [], None, 0, 0, 0, 0
    for path, number, function, clauses in contracts():
        name = path.split("/src/")[0]
        if name != crate:
            crate = name
            out += ["", f"### {crate}", ""]
            out += ["| Location | Function or type | Clauses | What it says | What it does not say | Mutant that the build refused |",
                    "|---|---|---|---|---|---|"]
        key = (path, function) if (path, function) in table else (path, "*")
        says, not_says, mutant = table.get(key, ("NO NOTE", "NO NOTE", "-"))
        used.add(key)
        functions += 1
        clauses_total += len(clauses)
        bare += says == "NO NOTE"
        mutated += mutant != "-" and not mutant.startswith("see ")
        counts = ", ".join(f"`{c}`" if clauses.count(c) == 1 else f"`{c}` x{clauses.count(c)}" for c in dict.fromkeys(clauses))
        out.append(f"| `engine/{path}:{number}` | `{function}` | {counts} | {says} | {not_says} | {mutant} |")
    orphans = sorted(set(table) - used)
    head = [f"Functions and types with a contract: {functions}. Clauses: {clauses_total}. "
            f"Rows with a recorded mutant: {mutated}. Rows with no note: {bare}."]
    if orphans:
        head.append("Notes that match no contract: " + ", ".join(f"`{p}` `{f}`" for p, f in orphans) + ".")
    return "<!-- contracts -->\n" + "\n".join(head + out) + "\n<!-- end contracts -->"


if "--names" in sys.argv:
    for path, number, function, clauses in contracts():
        print(path, function, number, len(clauses))
    sys.exit(0)
doc = root / "docs/PROOFS.md"
old = doc.read_text(encoding="utf-8")
block = render()
new = re.sub(r"<!-- contracts -->.*?<!-- end contracts -->", lambda _: block, old, flags=re.S)
if "--check" in sys.argv:
    sys.exit("docs/PROOFS.md has an old contract list" if new != old else 0)
doc.write_text(new, encoding="utf-8", newline="\n")
print(block.split("\n")[1])
