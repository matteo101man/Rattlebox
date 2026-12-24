#!/bin/bash
# Starts rb_gpu_host and blocks on it. Run inside WSL from the workspace that was built:
#   bazel build //rb_gpu_host //examples/blocks && bash examples/blocks/run.sh play
# Arguments: play [SECONDS] | shots DIR; --silent leaves the sound off.
set -uo pipefail
ws=$(cd "$(dirname "$0")/../.." && pwd)
export LD_LIBRARY_PATH=/usr/lib/wsl/lib GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA
export DISPLAY=${DISPLAY:-:0}
mode=${1:-play}; shift || true
dir=$(mktemp -d)
quiet() { grep -v -e DRI3 >&2; }
"$ws/bazel-bin/rb_gpu_host/rb_gpu_host" "$dir/gpu.sock" 2> >(quiet) &
host_pid=$!
trap 'kill "$host_pid" 2>/dev/null; rm -rf -- "$dir"' EXIT
"$ws/bazel-bin/examples/blocks/lantern_blocks" "$mode" "$dir/gpu.sock" "$@" 2> >(quiet)
status=$?
[ "$status" -eq 0 ] && wait "$host_pid"
exit "$status"
