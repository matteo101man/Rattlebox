#!/bin/bash
# Starts rb_gpu_host and house_viewer. Run inside Linux from the workspace that was built, for example
#   cd ~/rb/ws/NAME && ASSETS=REPOSITORY/assets bash examples/house_viewer/run.sh shots /tmp/shots
# Arguments: MODE [OUT] [SECONDS] [OPTION..]; see house_viewer's usage. Set ASSETS to the assets folder.
set -uo pipefail
ws=$(cd "$(dirname "$0")/../.." && pwd)
export mesa_glthread=true LD_LIBRARY_PATH=/usr/lib/wsl/lib GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA
export DISPLAY=${DISPLAY:-:0}
mode=${1:-free}; out=${2:-/tmp/house_viewer}; secs=${3:-24}
mkdir -p "$out"
dir=$(mktemp -d)
"$ws/bazel-bin/rb_gpu_host/rb_gpu_host" "$dir/gpu.sock" ${HOST_FLAGS:-} 2> >(grep -v -e DRI3 >&2) &
host_pid=$!
trap 'kill "$host_pid" 2>/dev/null; rm -rf -- "$dir"' EXIT
"$ws/bazel-bin/examples/house_viewer/house_viewer" "$dir/gpu.sock" "${ASSETS:?set ASSETS to the assets folder of the repository}" "$mode" "$out" "$secs" "${@:4}" 2> >(grep -v -e DRI3 >&2)
status=$?
[ "$status" -eq 0 ] && wait "$host_pid"
exit "$status"
