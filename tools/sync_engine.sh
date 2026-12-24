#!/bin/bash
# Copies engine/ to a build workspace on the Linux file system, where Bazel must run.
# Usage:  bash tools/sync_engine.sh [WORKSPACE]      (default: $RB_HOME/ws/main)
# Files that you removed from the source are removed from the copy. The files of Bazel stay.
# Also writes WORKSPACE/user.bazelrc: the disk cache, the job limit and the location of Rattle.
set -euo pipefail
. "$(dirname "$0")/env.sh"
dst=${1:-$RB_WS_ROOT/main}
src=$rb_root/engine
[ -f "$src/MODULE.bazel" ] || { echo "no module at $src" >&2; exit 1; }
command -v rsync >/dev/null || { echo "rsync is missing: run tools/setup.sh" >&2; exit 1; }
mkdir -p "$dst"
rsync -a --delete --exclude 'bazel-*' --exclude user.bazelrc --exclude MODULE.bazel.lock "$src/" "$dst/"
{
    echo "common --override_module=rattle=$RB_RATTLE"
    echo "build --disk_cache=$HOME/.cache/rattlebox-disk"
    echo "build --jobs=$RB_JOBS"
    echo "startup --host_jvm_args=-Xmx2g"
} > "$dst/user.bazelrc"
