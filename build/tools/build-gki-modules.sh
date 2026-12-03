#!/usr/bin/env bash
# Canonical repository build entry; usable from any working directory.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
exec python3 "$HERE/driver_matrix.py" build "$@"
