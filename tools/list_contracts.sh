#!/bin/bash
# Writes the contract list into docs/PROOFS.md. With --check, fails if the list is old.
# Usage: tools/list_contracts.sh [--check|--names]
set -euo pipefail
PY=$(command -v python3 >/dev/null && python3 -c "" 2>/dev/null && echo python3 || echo python)
exec "$PY" "$(dirname "$0")/list_contracts.py" "$@"
