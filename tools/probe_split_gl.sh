#!/bin/bash
# Measures the split design: one process owns the window, a second process draws in it with EGL and OpenGL.
# Python stand-in for the two Rattle programs. docs/ARCHITECTURE.md quotes its numbers.
# Usage:  bash tools/wsl.sh tools/probe_split_gl.sh      (run tools/setup.sh first)
. "$(dirname "$0")/env.sh"
rb_gpu_env
for r in "1280 720" "1920 1080"; do timeout 60 python3 "$rb_root/tools/probe_split_gl.py" $r; done
