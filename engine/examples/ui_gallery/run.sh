#!/bin/bash
# Starts rb_gpu_host and ui_gallery on it. Run inside WSL from the workspace that was built:
#   bazel build //rb_gpu_host //examples/ui_gallery && bash examples/ui_gallery/run.sh tour 10
# Modes: window [SECONDS], tour [SECONDS], compare DIR (ends non-zero if GPU and software pictures differ).
set -uo pipefail
ws=$(cd "$(dirname "$0")/../.." && pwd)
export LD_LIBRARY_PATH=/usr/lib/wsl/lib GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA
export DISPLAY=${DISPLAY:-:0}
mode=${1:-window}; shift || true
dir=$(mktemp -d)
quiet() { grep -v -e DRI3 >&2; }
"$ws/bazel-bin/rb_gpu_host/rb_gpu_host" "$dir/gpu.sock" 2> >(quiet) &
host_pid=$!
trap 'kill "$host_pid" 2>/dev/null; rm -rf -- "$dir"' EXIT
"$ws/bazel-bin/examples/ui_gallery/ui_gallery" "$mode" "$dir/gpu.sock" "$@" 2> >(quiet)
status=$?
[ "$status" -eq 0 ] && wait "$host_pid"
exit "$status"
