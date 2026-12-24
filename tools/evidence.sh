#!/bin/bash
# Writes docs/evidence/verdicts.txt from the current build. Run in WSL:  tools/wsl.sh tools/evidence.sh
set -euo pipefail
. "$(dirname "$0")/env.sh"
out=$rb_root/docs/evidence
mkdir -p "$out"
bash "$rb_root/tools/sync_engine.sh" "$RB_WS_ROOT/evidence"
cd "$RB_WS_ROOT/evidence"
flags="--remote_download_outputs=all"   # the cache can else leave out the .verdict files
targets="//rb_lanes //rb_math //rb_platform //rb_gpu //pilot_window //pilot_gpu //rb_gpu_host //examples/samurai_duel"
{
    echo "Date: $(date -u +%FT%TZ)"
    echo "Compiler: $(git -C "$RB_RATTLE_REPO" rev-parse HEAD 2>/dev/null || echo unknown)"
    echo
    echo "\$ bazel build $targets"
    bazel build $flags $targets 2>&1 | grep -E 'INFO: Build|ERROR|FAILED'
    echo
    echo "\$ bazel test //rb_math:rb_math_test //rb_gpu:rb_gpu_test"
    bazel test //rb_math:rb_math_test //rb_gpu:rb_gpu_test 2>&1 | grep -E 'PASSED|FAILED|Executed'
    for t in pilot_gpu pilot_window rb_gpu_host examples/samurai_duel; do
        n=${t##*/}
        echo
        echo "== //$t: the verdict action's outputs and the axioms it was given"
        bazel aquery "mnemonic(\"RattleVerdict\", //$t)" 2>/dev/null |
            awk '/Outputs:/ { print } /--axiom/ { getline; print "  --axiom " $1 } /verdict \\$/ { print "  rattle verdict" }'
        sha256sum "bazel-bin/$t/$n" "bazel-bin/$t/$n.verdict"
        if [ -f "bazel-bin/$t/$n.verdict.axioms" ]; then
            cp -f "bazel-bin/$t/$n.verdict.axioms" "$out/$n.verdict.axioms.txt"
            echo "CONDITIONAL verdict. Axioms, listed in full in $n.verdict.axioms.txt:"
            grep -E '^axiom ' "bazel-bin/$t/$n.verdict.axioms"
        else
            echo "Full verdict: no --axiom argument and no $n.verdict.axioms file."
        fi
    done
} > "$out/verdicts.txt"
