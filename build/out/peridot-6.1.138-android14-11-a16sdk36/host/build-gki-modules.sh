#!/usr/bin/env bash
# Versioned build entry. Uses existing kernel outputs without changing config/CRCs.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TOOLS=$(cd "$HERE/../../../tools" && pwd)
KERNEL_DIR=""
TARGET=android14-6.1-arm64-4k
OUT_DIR="$HERE/../../driver-builds"
JOBS=$(nproc)
DEVICE_RELEASE=""
usage() {
    echo "Usage: $0 -k <built-kernel-out> [-t target] [-o output-root] [-j jobs] [-r exact-release]" >&2
    echo "For signing, reference-module or KMI options use driver_matrix.py build --help." >&2
    exit 2
}
while getopts "k:t:r:o:j:h" opt; do
    case "$opt" in
        k) KERNEL_DIR=$OPTARG ;;
        t) TARGET=$OPTARG ;;
        r) DEVICE_RELEASE=$OPTARG ;;
        o) OUT_DIR=$OPTARG ;;
        j) JOBS=$OPTARG ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))
[[ -n "$KERNEL_DIR" && $# -eq 0 ]] || usage
args=(build --kernel-out "$KERNEL_DIR" --target "$TARGET" --out "$OUT_DIR" --jobs "$JOBS")
[[ -z "$DEVICE_RELEASE" ]] || args+=(--expected-release "$DEVICE_RELEASE")
exec python3 "$TOOLS/driver_matrix.py" "${args[@]}"
