#!/bin/bash
# Fails on anything that breaks docs/ARCHITECTURE.md's binding rules. A text check, not a proof.
#   tools/audit.sh [DIR]   (default: engine/ and games/ beside tools/)
set -uo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
if [ $# -gt 0 ]; then dirs=("$@"); else dirs=(); for d in "$root/engine" "$root/games"; do [ -d "$d" ] && dirs+=("$d"); done; fi
[ ${#dirs[@]} -gt 0 ] || { echo "audit: nothing to check" >&2; exit 1; }
bad=0
report() { echo "audit: $1:"; echo "$2" | sed 's/^/  /'; bad=1; }
# files PATTERN...: files of the dirs, without Bazel's links.
files() { find "${dirs[@]}" -name 'bazel-*' -prune -o -type f \( "$@" \) -print; }
# search REGEX: reads file names, prints matching lines without comment lines.
search() { while IFS= read -r f; do grep -HnE -- "$1" "$f" | grep -vE '^[^:]+:[0-9]+:[[:space:]]*(//|#([^!\[]|$)|--)'; done; }

out=$(files -name '*.rs' -o -name '*.c' -o -name '*.cc' -o -name '*.cpp' -o -name '*.h')
[ -n "$out" ] && report "Rust, C or C++ source" "$out"
out=$(files -name '*.rt' | search 'dialect[[:space:]]*\([[:space:]]*Rust')
[ -n "$out" ] && report "Rust dialect" "$out"
out=$(files -name '*.rt' | grep -v '/rb_gl/' | search '(^|[^A-Za-z0-9_])extern[[:space:]]+("[^"]*"|fn|crate|\{)|#\[no_mangle|export_name')
[ -n "$out" ] && report "foreign code outside rb_gl" "$out"
out=$(files -name '*.rt' | search '(^|[^A-Za-z0-9_])asm[[:space:]]+fn|global_asm')
[ -n "$out" ] && report "assembly" "$out"
builds() { files -name BUILD.bazel -o -name '*.bzl'; }
out=$(builds | search 'rust_deps')
[ -n "$out" ] && report "rust_deps" "$out"
out=$(builds | grep -vE '/(rb_gl|rb_gpu_host)/' | search '(cc_deps|axioms)[[:space:]]*=')
[ -n "$out" ] && report "cc_deps or axioms outside rb_gl and rb_gpu_host" "$out"
out=$(builds | grep -vE '/(rb_gl|rb_gpu_host)/' | search '//rb_gl([^A-Za-z0-9_]|$)')
[ -n "$out" ] && report "a target other than rb_gpu_host depends on rb_gl" "$out"
out=$(builds | grep -E '/rb_gpu_host/' | search 'axioms[[:space:]]*=' | grep -vE 'axioms[[:space:]]*=[[:space:]]*\["rb_gl"\],?[[:space:]]*$')
[ -n "$out" ] && report "rb_gpu_host assumes more than rb_gl" "$out"
out=$(builds | search '(^|[^A-Za-z0-9_])(proved[[:space:]]*=[[:space:]]*False|unproved(_tests)?[[:space:]]*=|baseline[[:space:]]*=[[:space:]]*True)')
# Allowed only in a rule named *.fast.
if [ -n "$out" ]; then
    out=$(builds | while IFS= read -r f; do
        awk -v f="$f" '
            /^[a-z_]+\(/ { rule = ""; unproved = "" }
            /^[[:space:]]*#/ { next }
            /(^|[^A-Za-z0-9_])name[[:space:]]*=[[:space:]]*"/ { n = $0; sub(/.*name[[:space:]]*=[[:space:]]*"/, "", n); sub(/".*/, "", n); if (rule == "") rule = n }
            /proved[[:space:]]*=[[:space:]]*False|unproved(_tests)?[[:space:]]*=|baseline[[:space:]]*=[[:space:]]*True/ { unproved = unproved f ":" FNR ": " $0 "\n" }
            /\)[[:space:]]*$/ { if (unproved != "" && rule !~ /\.fast$/) printf "%s", unproved; unproved = "" }
        ' "$f"
    done)
    [ -n "$out" ] && report "unproved outside a *.fast target" "$out"
fi
out=$(files -name '*.antt' | search '(^|[[:space:]])(postulate|primitive)([[:space:]]|$)|Prim\.Axiom|Postulates\.')
[ -n "$out" ] && report "axioms in proofs" "$out"
[ "$bad" -eq 0 ] && echo "audit: ok"
exit "$bad"
