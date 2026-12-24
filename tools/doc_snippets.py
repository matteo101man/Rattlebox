#!/usr/bin/env python3
"""Copies compiled code into the guides.

A guide has `<!-- snippet: NAME -->` before a code block. The block gets the text between
`// [NAME]` and `// [end]` in engine/examples/guide/src/.
A block after `<!-- asset-snippet: NAME -->` gets its text from engine/rb_asset/src/guide.rt.

    python tools/doc_snippets.py          write the guides
    python tools/doc_snippets.py --check  fail if a guide differs from the code
"""
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
def read(sources):
    found = {}
    for source in sources:
        for name, body in re.findall(r"// \[(\w+)\]\n(.*?)// \[end\]\n", source.read_text(encoding="utf-8"), re.S):
            if name in found:
                sys.exit(f"two snippets have the name {name}")
            found[name] = body.rstrip()
    return found


# Marker word, the sources of its snippets, and the documents that use it.
sets = (
    ("snippet", sorted((root / "engine/examples/guide/src").glob("*.rt")),
     sorted((root / "docs/guide").glob("*.md")) + [root / "docs/BEVY_TO_RATTLEBOX.md"]),
    ("asset-snippet", [root / "engine/rb_asset/src/guide.rt"], [root / "docs/guide/assets.md"]),
)
stale = []
unused = []
for word, sources, docs in sets:
    snippets = read(sources)
    used = set()

    def block(match):
        name = match.group(2)
        if name not in snippets:
            sys.exit(f"no snippet has the name {name}")
        used.add(name)
        return f"{match.group(1)}```rattle\n{snippets[name]}\n```\n"

    marker = re.compile(r"(<!-- " + word + r": (\w+) -->\n)(```rattle\n.*?```\n)?", re.S)
    for doc in docs:
        if not doc.exists():
            continue
        old = doc.read_text(encoding="utf-8")
        new = marker.sub(block, old)
        if new != old:
            stale.append(doc.relative_to(root).as_posix())
            if "--check" not in sys.argv:
                doc.write_text(new, encoding="utf-8", newline="\n")
    unused += sorted(set(snippets) - used)
if "--check" in sys.argv and stale:
    sys.exit("out of date: " + ", ".join(stale))
print("changed:" if stale else "no change", ", ".join(stale))
if unused:
    print("snippets that no guide uses:", ", ".join(unused))
