#!/bin/bash
# Starts the GPU host and then the game side of the pilot. Build first:
#   bash tools/wsl.sh tools/agent_build.sh main build //rb_gpu_host //pilot_gpu </dev/null
#   bash tools/wsl.sh tools/run_pilot_gpu.sh [SECONDS [WIDTH HEIGHT [CAPTURE.ppm]]]
set -uo pipefail
. "$(dirname "$0")/env.sh"
bin=$RB_WS_ROOT/${RB_WS:-main}/bazel-bin
host=$bin/rb_gpu_host/rb_gpu_host
game=$bin/pilot_gpu/pilot_gpu
[ -x "$host" ] && [ -x "$game" ] || { echo "build first (see the top of this script)" >&2; exit 1; }
rb_gpu_env
dir=$(mktemp -d)
"$host" "$dir/gpu.sock" &
host_pid=$!
trap 'kill "$host_pid" 2>/dev/null; rm -rf -- "$dir"' EXIT
"$game" "$dir/gpu.sock" "${1:-10}" "${@:2}"
status=$?
if [ "$status" -eq 0 ]; then
    wait "$host_pid"
    status=$?
fi
exit "$status"
