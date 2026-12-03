#!/system/bin/sh
# No device images have been changed by this project.
# The disposable child-process fixture restores its data before exiting.
set -eu
CLIENT="${1:-/data/local/tmp/appmemctl}"
if [ ! -x "$CLIENT" ]; then
    echo "Missing executable: $CLIENT" >&2
    exit 1
fi
exec "$CLIENT" selftest
