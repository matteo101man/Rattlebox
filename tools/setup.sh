#!/bin/bash
# Makes a clean Ubuntu 24.04 (WSL2 or native) ready to build Rattlebox. You can run it again at any time:
# each step first looks if its work is already done.
#   bash tools/setup.sh [--bootstrap] [--no-build]
#     --bootstrap   build the Rattle compiler from source (hours), do not use the prebuilt one
#     --no-build    stop before the first Rattlebox build
# Variables (all optional):
#   RB_HOME            folder for Rattle and the build workspaces (default: ~/rb)
#   RB_JOBS            Bazel jobs (default: 3)
#   RB_RATTLE_SOURCE   clone Rattle from here (default: https://github.com/anthropics/rattle)
#   RB_COMPILER        a local copy of the prebuilt compiler (default: download)
set -euo pipefail
. "$(dirname "$0")/env.sh"

rattle_url=${RB_RATTLE_SOURCE:-https://github.com/anthropics/rattle}
compiler_repo=Divij-Bhoj/rattle-playground
compiler_release=compiler-3237c14
compiler_sha=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
bazelisk_version=v1.31.0
bazelisk_sha=37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1
packages="build-essential ca-certificates curl git pkg-config python3 rsync unzip xz-utils
          libglx-dev libx11-dev libopengl-dev libglx0 libx11-6 libopengl0 libgl1-mesa-dri"

bootstrap=0
build=1
for arg in "$@"; do
    case $arg in
        --bootstrap) bootstrap=1 ;;
        --no-build) build=0 ;;
        *) sed -n 2,12p "$0"; exit 2 ;;
    esac
done
step() { echo; echo "== $1"; }
die() { echo "setup: $1" >&2; exit 1; }
root_do() { if [ "$(id -u)" -eq 0 ]; then "$@"; else sudo "$@"; fi; }
sum_of() { sha256sum "$1" | cut -d' ' -f1; }

step "Machine"
[ "$(uname -s)-$(uname -m)" = Linux-x86_64 ] || die "Linux on x86-64 is necessary"
grep -q -m1 avx2 /proc/cpuinfo || die "a processor with AVX2 is necessary"
. /etc/os-release
[ "$ID-$VERSION_ID" = ubuntu-24.04 ] || echo "note: tested only on Ubuntu 24.04; this is $PRETTY_NAME"
memory=$(awk '/MemTotal/ { print int($2 / 1048576) }' /proc/meminfo)
echo "memory: ${memory} GiB (build: 16 GiB; --bootstrap: 32 GiB)"

step "Packages"
missing=
for p in $packages; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'ok installed' || missing="$missing $p"
done
if [ -n "$missing" ]; then
    echo "install:$missing"
    root_do env DEBIAN_FRONTEND=noninteractive apt-get update -q
    root_do env DEBIAN_FRONTEND=noninteractive apt-get install -y -q $missing
else
    echo "all present"
fi

step "Bazel"
if command -v bazel >/dev/null; then
    echo "present: $(command -v bazel)"
else
    tmp=$(mktemp -d)
    curl --proto '=https' --tlsv1.2 -fsSL -o "$tmp/bazelisk" \
        "https://github.com/bazelbuild/bazelisk/releases/download/$bazelisk_version/bazelisk-linux-amd64"
    [ "$(sum_of "$tmp/bazelisk")" = "$bazelisk_sha" ] || die "bazelisk: the SHA-256 sum is wrong"
    root_do install -m 755 "$tmp/bazelisk" /usr/local/bin/bazel
    rm -rf -- "$tmp"
fi

step "Rattle at $RB_RATTLE_COMMIT"
if [ ! -d "$RB_RATTLE_REPO/.git" ]; then
    [ -e "$RB_RATTLE_REPO" ] && die "$RB_RATTLE_REPO exists and is not a git checkout"
    mkdir -p "$RB_HOME"
    git clone --no-checkout "$rattle_url" "$RB_RATTLE_REPO"
    git -C "$RB_RATTLE_REPO" checkout -q "$RB_RATTLE_COMMIT"
fi
head=$(git -C "$RB_RATTLE_REPO" rev-parse HEAD)
if [ "$head" != "$RB_RATTLE_COMMIT" ]; then
    [ -z "$(git -C "$RB_RATTLE_REPO" status --porcelain)" ] || die "$RB_RATTLE_REPO has changes; not touched"
    git -C "$RB_RATTLE_REPO" cat-file -e "$RB_RATTLE_COMMIT" 2>/dev/null || git -C "$RB_RATTLE_REPO" fetch -q origin
    git -C "$RB_RATTLE_REPO" checkout -q "$RB_RATTLE_COMMIT"
fi
echo "ok: $RB_RATTLE_REPO"

step "Compiler"
compiler=$RB_RATTLE/build/rattle
marker=$RB_RATTLE/build/rattle.from-source    # holds the sum of a compiler that --bootstrap made
if [ -x "$compiler" ] && [ "$(sum_of "$compiler")" = "$compiler_sha" ]; then
    echo "present: the prebuilt compiler, SHA-256 correct"
elif [ -x "$compiler" ] && [ -f "$marker" ] && [ "$(sum_of "$compiler")" = "$(cat "$marker")" ]; then
    echo "present: a compiler that this script built from source"
elif [ "$bootstrap" -eq 1 ]; then
    if ! command -v rustup >/dev/null; then
        curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain none
        . "$HOME/.cargo/env"
    fi
    (cd "$RB_RATTLE_REPO/antt" &&
        rustup toolchain install nightly-2026-08-15 --profile minimal -c clippy -c rustfmt &&
        rustup target add x86_64-unknown-linux-musl)
    echo "bootstrap: this takes some hours"
    (cd "$RB_RATTLE" && ./bootstrap.sh)
    sum_of "$compiler" > "$marker"
else
    if [ -n "${RB_COMPILER:-}" ]; then
        source_file=$RB_COMPILER
    else
        tmp=$(mktemp -d)
        source_file=$tmp/rattle
        curl --proto '=https' --tlsv1.2 -fL -o "$source_file" \
            "https://github.com/$compiler_repo/releases/download/$compiler_release/rattle"
    fi
    [ "$(sum_of "$source_file")" = "$compiler_sha" ] || die "compiler: the SHA-256 sum is wrong: $source_file"
    echo "SHA-256 correct"
    if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
        gh attestation verify "$source_file" --repo "$compiler_repo" || die "compiler: the attestation check failed"
        echo "attestation: verified"
    else
        echo "attestation: SKIPPED (gh is not installed or not signed in). Only the SHA-256 sum was checked."
        echo "  Manual check:  gh attestation verify $compiler --repo $compiler_repo"
    fi
    mkdir -p "$RB_RATTLE/build"
    install -m 755 "$source_file" "$compiler"
fi

if [ "$build" -eq 1 ]; then
    step "Build (the first time, Bazel downloads the Rust toolchain and checks all proofs)"
    bash "$rb_root/tools/agent_build.sh" game build //rb_gpu_host //examples/hello </dev/null ||
        die "the build failed; see $RB_WS_ROOT/game.log"
    echo
    echo "Ready. Start the example:  bash tools/wsl.sh tools/run_game.sh hello"
else
    echo
    echo "Ready. Build:  bash tools/wsl.sh tools/agent_build.sh game build //rb_gpu_host //examples/hello </dev/null"
fi
