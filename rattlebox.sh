#!/bin/bash
# Rattlebox: builds what has changed, then starts the graphics host and the game.
# Run inside the project's WSL distribution (on Windows, double-click rattlebox.bat):
#   bash rattlebox.sh [--assets DIR] [--characters DIR] [--size 1920x1080] [--bot] [--shots DIR] [--bench S]
# RB_WS names the build workspace under $RB_HOME/ws (default: game; see tools/env.sh). RB_NOBUILD=1 skips the
# build. The settings are kept in ~/.config/rattlebox/settings.txt, or in the file RB_SETTINGS names.
set -uo pipefail
root=$(cd "$(dirname "$0")" && pwd)
. "$root/tools/env.sh"
name=${RB_WS:-game}
ws=$RB_WS_ROOT/$name
if [ -z "${RB_NOBUILD:-}" ]; then
    echo "Building (the first time takes a while)..."
    bash "$root/tools/agent_build.sh" "$name" build //rb_gpu_host //examples/samurai_duel </dev/null || {
        echo "The build failed; see $ws.log"
        exit 1
    }
fi
rb_gpu_env
export mesa_glthread=true
settings=${RB_SETTINGS:-${XDG_CONFIG_HOME:-$HOME/.config}/rattlebox/settings.txt}
mkdir -p -- "$(dirname "$settings")"
dir=$(mktemp -d)
host_pid=
cleanup() {
    [ -n "$host_pid" ] && kill "$host_pid" 2>/dev/null
    rm -rf -- "$dir"
}
trap cleanup EXIT INT TERM
# "Failed to attach to x11 shm" means nothing reaches the screen: it is an error, so it is not filtered.
quiet() { grep --line-buffered -v -e DRI3 >&2; }
"$ws/bazel-bin/rb_gpu_host/rb_gpu_host" "$dir/gpu.sock" ${HOST_FLAGS:-} 2> >(quiet) &
host_pid=$!
for _ in $(seq 100); do
    [ -S "$dir/gpu.sock" ] && break
    sleep 0.05
done
"$ws/bazel-bin/examples/samurai_duel/samurai_duel" --socket "$dir/gpu.sock" --assets "$root/assets" --settings "$settings" "$@" 2> >(quiet)
status=$?
if [ "$status" -eq 0 ]; then
    # The host ends when its one client leaves.
    for _ in $(seq 60); do
        kill -0 "$host_pid" 2>/dev/null || break
        sleep 0.05
    done
fi
exit "$status"
