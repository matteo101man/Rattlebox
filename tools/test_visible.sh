#!/bin/bash
# Fails if a program's window is black, or if a frame in it is torn. Frames read back with glReadPixels can't show that, so this reads the
# X window itself while the program runs. The host draws each frame's number at the top, middle and bottom
# (tools/check_display.py). Build the programs first, then in Linux:
#   bash tools/test_visible.sh WORKSPACE [NAME..]     NAME: pilot_gpu hello blocks house_viewer samurai_duel
# WINDOWS_SHOTS=DIR also saves what Windows shows (tools/capture_window.ps1) to DIR/NAME-N.png.
set -uo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
. "$root/tools/env.sh"
ws=${1:?usage: test_visible.sh WORKSPACE [NAME..]}
shift
[ -d "$ws/bazel-bin" ] || ws=$RB_WS_ROOT/$ws
[ $# -gt 0 ] || set -- pilot_gpu hello blocks house_viewer samurai_duel
rb_gpu_env
bin=$ws/bazel-bin
assets=${ASSETS:-$root/assets}
failed=0
for name in "$@"; do
    dir=$(mktemp -d)
    "$bin/rb_gpu_host/rb_gpu_host" "$dir/gpu.sock" --counter > "$dir/host.log" 2>&1 &
    host=$!
    wait_for=8
    case $name in
        pilot_gpu) "$bin/pilot_gpu/pilot_gpu" "$dir/gpu.sock" 40 > "$dir/game.log" 2>&1 & ;;
        hello) (cd "$ws" && exec "$bin/examples/hello/hello" --socket "$dir/gpu.sock") > "$dir/game.log" 2>&1 & ;;
        blocks) "$bin/examples/blocks/lantern_blocks" play "$dir/gpu.sock" 40 --silent > "$dir/game.log" 2>&1 & ;;
        house_viewer) "$bin/examples/house_viewer/house_viewer" "$dir/gpu.sock" "$assets" duel "$dir" 40 > "$dir/game.log" 2>&1 & wait_for=14 ;;
        samurai_duel) "$bin/examples/samurai_duel/samurai_duel" --socket "$dir/gpu.sock" --assets "$assets" --characters "$assets/characters" --bot > "$dir/game.log" 2>&1 & wait_for=20 ;;
        *) echo "test_visible: unknown program $name" >&2; kill "$host"; exit 2 ;;
    esac
    game=$!
    sleep "$wait_for"
    window=$(grep -ao 'drawing into window 0x[0-9a-f]*' "$dir/host.log" | awk '{print $4}' | head -1)
    line=$(python3 "$root/tools/check_window.py" | grep -w -- "${window:-none}")
    mean=$(echo "$line" | awk '{for (i = 1; i < NF; i++) if ($i == "mean") print $(i + 1)}')
    display=$([ -n "$window" ] && python3 "$root/tools/check_display.py" "$window" 3)
    whole=$?
    if [ -n "${WINDOWS_SHOTS:-}" ]; then
        powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w "$root/tools/capture_window.ps1")" -out "$(wslpath -w "$WINDOWS_SHOTS")\\$name" | tr -d '\r'
    fi
    kill "$game" 2>/dev/null; wait "$game" 2>/dev/null
    kill "$host" 2>/dev/null; wait "$host" 2>/dev/null
    if grep -aq 'x11 shm' "$dir/host.log" "$dir/game.log"; then
        echo "FAIL $name: \"x11 shm\" errors: nothing reaches the window"; failed=1
    elif awk -v m="${mean:-0}" 'BEGIN { exit !(m > 1.0) }'; then
        if [ "$whole" -eq 0 ]; then
            echo "ok   $name: window $window, mean brightness $mean; $display"
        else
            echo "FAIL $name: torn or stopped frames: $display"; failed=1
        fi
    else
        echo "FAIL $name: window ${window:-never opened} is black or missing (mean ${mean:-none})"; failed=1
        for log in "$dir/host.log" "$dir/game.log"; do tail -n 5 "$log"; done
    fi
    rm -rf -- "$dir"
done
exit "$failed"
