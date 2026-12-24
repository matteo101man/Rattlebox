#!/bin/bash
# Usage:  bash tools/wsl.sh tools/agent_build.sh NAME build|test|run TARGET.. </dev/null
# Copies engine/ into a private workspace, $RB_HOME/ws/NAME, and runs Bazel there, so agents can build at once.
# Prints errors, open goals and the last lines of Bazel. The full log is $RB_HOME/ws/NAME.log.
# Exits with the code of Bazel.
set -uo pipefail
. "$(dirname "$0")/env.sh"
name=${1:?usage: agent_build.sh NAME build|test|run TARGET..}
shift
ws=$RB_WS_ROOT/$name
bash "$rb_root/tools/sync_engine.sh" "$ws" || exit 1
cd "$ws" || exit 1
bazel "$@" > "$ws.log" 2>&1; code=$?
tr '\r' '\n' < "$ws.log" | grep -vE '^(Loading|Analyzing|\[[0-9]|Computing|Starting)' | head -c "${LIMIT:-12000}"
echo "bazel exit $code"; exit $code
