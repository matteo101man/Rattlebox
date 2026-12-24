#!/bin/bash
# Copies the starter project to a new package of a workspace and renames it.
# Usage (in WSL): bash tools/new_game.sh WORKSPACE NAME      makes WORKSPACE/games/NAME
set -euo pipefail
ws=${1:?usage: new_game.sh WORKSPACE NAME}
name=${2:?usage: new_game.sh WORKSPACE NAME}
[[ $name =~ ^[a-z][a-z0-9_]*$ ]] || { echo "new_game: NAME must be lower-case letters, digits and _" >&2; exit 1; }
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$ws/games/$name
[ -e "$dest" ] && { echo "new_game: $dest exists" >&2; exit 1; }
mkdir -p "$ws/games"
cp -r "$root/engine/examples/template" "$dest"
sed -i "s/name = \"template\"/name = \"$name\"/" "$dest/BUILD.bazel"
sed -i "s/Engine::open(\"template\"/Engine::open(\"$name\"/" "$dest/src/main.rt"
sed -i "s/\\btemplate\\b/$name/g" "$dest/proofs/Lib.antt" "$dest/specs/Lib.antt"
echo "made $dest. Build it with: bazel build //games/$name"
