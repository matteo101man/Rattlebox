#!/bin/bash
# Builds nothing. Starts rb_gpu_host and an example game. Build the two targets first:
#   bash tools/wsl.sh tools/agent_build.sh game build //rb_gpu_host //examples/hello </dev/null
#   bash tools/wsl.sh tools/run_game.sh hello [--frames N --capture FILE.ppm --mute]
# The workspace is the current folder if it has bazel-bin, else $RB_HOME/ws/$RB_WS (RB_WS default: game).
# A first word games/NAME is a game from tools/new_game.sh. A plain NAME is in examples/.
set -uo pipefail
. "$(dirname "$0")/env.sh"
game=${1:?usage: run_game.sh NAME [OPTION..]}
shift
[ -d bazel-bin ] || cd "$RB_WS_ROOT/${RB_WS:-game}" || { echo "run_game: build first (see the top of this script)" >&2; exit 1; }
case $game in games/*) bin=bazel-bin/$game/${game##*/} ;; */*) bin=$game ;; *) bin=bazel-bin/examples/$game/$game ;; esac
rb_gpu_env
dir=$(mktemp -d)
bazel-bin/rb_gpu_host/rb_gpu_host "$dir/gpu.sock" 2> >(grep -v -e DRI3 >&2) &
host=$!
trap 'kill "$host" 2>/dev/null; rm -rf -- "$dir"' EXIT
"$bin" --socket "$dir/gpu.sock" "$@"
status=$?
[ "$status" -eq 0 ] && wait "$host"
exit "$status"
