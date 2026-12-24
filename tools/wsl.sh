#!/bin/bash
# Runs a script of this repository in the Linux environment.
# Usage:  bash tools/wsl.sh SCRIPT_IN_REPO [ARGS]
# From Git Bash on Windows, the script runs in the WSL distribution RB_DISTRO (default: Rattlebox).
# On Linux, or in WSL, the script runs directly.
set -euo pipefail
script=${1:?usage: wsl.sh SCRIPT_IN_REPO [ARGS]}
shift
root=$(cd "$(dirname "$0")/.." && { pwd -W 2>/dev/null || pwd; })
command -v wsl.exe >/dev/null && command -v cygpath >/dev/null || exec bash "$root/$script" "$@"
distro=${RB_DISTRO:-Rattlebox}
export MSYS_NO_PATHCONV=1
here=$(wsl.exe -d "$distro" -- wslpath -a "$root" </dev/null | tr -d '\r')
[ -n "$here" ] || { echo "wsl.sh: the WSL distribution '$distro' does not answer" >&2; exit 1; }
export WSLENV=RB_HOME:RB_WS:RB_JOBS:LIMIT${WSLENV:+:$WSLENV}
exec wsl.exe -d "$distro" -- bash "$here/$script" "$@"
