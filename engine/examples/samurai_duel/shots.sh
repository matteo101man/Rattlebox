#!/bin/bash
# Takes the game's scripted pictures (PPM) into a folder, and checks that its window really shows them: a
# capture reads the frame before it is presented, so it can look right over a black window.
#   bash shots.sh OUT [game options]      (in WSL; RB_WS names the build workspace, see rattlebox.sh)
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
export DISPLAY=${DISPLAY:-:0}
out=$1; shift
mkdir -p "$out"
log=$(mktemp)
# The pictures are taken with the default settings, not the player's.
export RB_SETTINGS=$(mktemp)
RB_NOBUILD=1 timeout 600 bash "$root/rattlebox.sh" --title "Rattlebox test" --shots "$out" "$@" > "$log" 2>&1 &
pid=$!
seen=1
for _ in $(seq 600); do
    grep -q '^shot 03' "$log" && break
    kill -0 "$pid" 2>/dev/null || break
    sleep 0.2
done
python3 "$here/window_shown.py" "$root/tools/check_window.py" "$log" && seen=0
wait "$pid"
status=$?
grep -v '^state ' "$log"
if grep -q 'x11 shm' "$log"; then
    echo "shots: the window system refused the frames"
    seen=1
fi
rm -f -- "$log" "$RB_SETTINGS"
[ "$status" -eq 0 ] && [ "$seen" -eq 0 ]
