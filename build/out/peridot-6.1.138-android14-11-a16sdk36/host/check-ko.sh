#!/usr/bin/env bash
# Audits every import and CRC, including '__' names. No kernel/device changes.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TOOLS=$(cd "$HERE/../../../tools" && pwd)
KDIR=${1:?Usage: check-ko.sh kernel-out module.ko [module.ko ...]}
shift
exec python3 "$TOOLS/ko_audit.py" --kernel-out "$KDIR" "$@"
