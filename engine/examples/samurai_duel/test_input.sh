#!/bin/bash
# The real input path: starts the built game and drives it with input_test.py. Run in WSL from anywhere.
# RB_WS names the build workspace (see rattlebox.sh). The window appears on the desktop for about a minute.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
export DISPLAY=${DISPLAY:-:0}
log=$(mktemp)
settings=$(mktemp)
RB_NOBUILD=1 timeout 300 bash "$root/rattlebox.sh" --dump --seed 5 --size 1600x900 --title "Rattlebox test" --settings "$settings" > "$log" 2>&1 &
pid=$!
python3 "$here/input_test.py" "$log" "$settings"
result=$?
wait "$pid"
status=$?
echo "the game left with $status"
grep -v '^state ' "$log" | tail -8
if grep -q "x11 shm" "$log"; then
    echo "test_input: the window system refused the frames"
    result=1
fi
rm -f -- "$log" "$settings"
[ "$result" -eq 0 ] && [ "$status" -eq 0 ]
