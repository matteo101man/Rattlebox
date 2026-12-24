#!/bin/bash
# pilot_window has to end early on Escape and on a close request. Run in WSL after a build.
# Build first:  bash tools/wsl.sh tools/agent_build.sh main build //pilot_window </dev/null
. "$(dirname "$0")/env.sh"
export DISPLAY=${DISPLAY:-:0}
fail=0
for what in escape close; do
    "$RB_WS_ROOT/${RB_WS:-main}/bazel-bin/pilot_window/pilot_window" 30 > /tmp/poke.log 2>&1 &
    pid=$!
    sleep 1
    python3 "$rb_root/tools/poke_window.py" 'Rattlebox pilot' "$what"
    wait "$pid"; status=$?
    echo "$what: exit $status, $(cat /tmp/poke.log)"
    grep -qE 'seconds [0-9]$' /tmp/poke.log && [ "$status" -eq 0 ] || fail=1
done
[ "$fail" -eq 0 ] && echo "input: ok"
exit "$fail"
