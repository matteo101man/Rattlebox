#!/bin/bash
# Checks the starter project: copies it under a new name into a build workspace, then builds it.
# Usage (in WSL, after a build in that workspace): bash tools/test_template.sh ~/rb/ws/NAME
set -euo pipefail
. "$(dirname "$0")/env.sh"
ws=${1:?usage: test_template.sh WORKSPACE}
root=$(cd "$(dirname "$0")/.." && pwd)
name=template_check
rm -rf -- "$ws/games/$name"
bash "$root/tools/new_game.sh" "$ws" "$name"
cd "$ws"
bazel build --jobs="$RB_JOBS" "//games/$name"
test -x "bazel-bin/games/$name/$name"
echo "template: PASS"
rm -rf -- "$ws/games/$name"
