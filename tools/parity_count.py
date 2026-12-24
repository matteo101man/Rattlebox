#!/usr/bin/env python3
"""Counts done / partial / missing in the parity tables and writes the counts into docs/STATUS.md.

    python tools/parity_count.py          update docs/STATUS.md
    python tools/parity_count.py --check  fail if the counts in docs/STATUS.md are old

A feature row is a table row in docs/parity/*.md whose second cell is done, partial or missing.
A row is "not a Bevy feature" if its crate is game code or physics, or if the row says so.
A crate row is a row of docs/STATUS.md whose first cell starts with `bevy_`.
"""
import collections
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
states = ("done", "partial", "missing", "not applicable")
own_files = {"rb_combat", "rb_destruct", "rb_duel", "rb_duel_audio", "rb_duel_ui", "rb_noise", "rb_physics"}
own_words = re.compile(r"not in bevy|beyond bevy|no bevy counterpart|not part of bevy", re.I)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


bevy, own = collections.Counter(), collections.Counter()
for table in sorted((root / "docs/parity").glob("*.md")):
    for line in table.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            row = cells(line)
            if len(row) > 1 and row[1] in states:
                extra = table.stem in own_files or own_words.search(line)
                (own if extra else bevy)[row[1]] += 1

status = root / "docs/STATUS.md"
text = status.read_text(encoding="utf-8")
crates = collections.Counter()
rows = 0
for line in text.splitlines():
    if line.startswith("| bevy_"):
        row = cells(line)
        if row[2] not in states:
            sys.exit(f"unknown state in: {line}")
        crates[row[2]] += 1
        rows += 1
if rows != 67:
    sys.exit(f"docs/STATUS.md has {rows} crate rows, not 67")

block = "<!-- counts -->\n| What is counted | done | partial | missing | not applicable | total |\n|---|---|---|---|---|---|\n"
for name, count in (("Bevy crates", crates), ("Listed Bevy features", bevy), ("Listed features that Bevy does not have", own)):
    block += f"| {name} | " + " | ".join(str(count[s]) for s in states) + f" | {sum(count.values())} |\n"
block += "<!-- end counts -->"
new = re.sub(r"<!-- counts -->.*?<!-- end counts -->", lambda _: block, text, flags=re.S)
if "--check" in sys.argv:
    sys.exit("docs/STATUS.md has old counts" if new != text else 0)
status.write_text(new, encoding="utf-8", newline="\n")
print(block)
