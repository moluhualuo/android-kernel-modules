#!/usr/bin/env bash
# Packages only the audited manifest and its named artifacts.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TOOLS=$(cd "$HERE/../../../tools" && pwd)
[[ $# -eq 2 ]] || { echo "Usage: $0 <audited-dist-directory> <new-package.tar.gz>" >&2; exit 2; }
exec python3 "$TOOLS/driver_matrix.py" package --build "$1" --out "$2"
