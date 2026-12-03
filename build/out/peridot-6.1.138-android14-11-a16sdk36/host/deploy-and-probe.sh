#!/usr/bin/env bash
# Host-side deploy: push the built artifacts to a connected device and run the
# before/after probe. Nothing is flashed; modules load into the running kernel.
#
# Usage: ./deploy-and-probe.sh [-s SERIAL] [-d DIST_DIR]
set -euo pipefail

DIST=$(cd "$(dirname "$0")/../module" && pwd)
SERIAL=""

while getopts "s:d:h" opt; do
	case "$opt" in
		s) SERIAL=$OPTARG ;;
		d) DIST=$OPTARG ;;
		*) sed -n '2,8p' "$0"; exit 2 ;;
	esac
done

adb_() { if [ -n "$SERIAL" ]; then adb -s "$SERIAL" "$@"; else adb "$@"; fi; }

for f in modhide.ko mstd.ko modhidectl appmemctl hide_probe.sh; do
	[ -f "$DIST/$f" ] || { echo "missing $DIST/$f" >&2; exit 2; }
done

state=$(adb_ get-state 2>&1) || { echo "adb: $state" >&2; exit 3; }

echo "== device: $(adb_ shell getprop ro.product.model | tr -d '\r') / $(adb_ shell uname -r | tr -d '\r')"

adb_ push "$DIST/modhide.ko" "$DIST/mstd.ko" "$DIST/modhidectl" "$DIST/appmemctl" "$DIST/hide_probe.sh" /data/local/tmp/ >/dev/null
adb_ shell "chmod 755 /data/local/tmp/modhidectl /data/local/tmp/appmemctl /data/local/tmp/hide_probe.sh"

# Root shell differs per ROM: try su -c, plain sh, then adb root.
if adb_ shell "su -c 'id -u'" 2>/dev/null | tr -d '\r' | grep -qx 0; then
	SU="su -c"
elif adb_ shell id -u | tr -d '\r' | grep -qx 0; then
	SU=""
else
	echo "no root shell on device (adb root / su unavailable)" >&2
	exit 4
fi

echo "== running probe"
if [ -n "$SU" ]; then
	adb_ shell "$SU 'sh /data/local/tmp/hide_probe.sh'"
else
	adb_ shell "sh /data/local/tmp/hide_probe.sh"
fi

adb_ pull /data/local/tmp/hide_probe.txt "$DIST/hide_probe-$(date +%Y%m%d-%H%M%S).txt" >/dev/null
echo "== pulled: $DIST/hide_probe-*.txt"
