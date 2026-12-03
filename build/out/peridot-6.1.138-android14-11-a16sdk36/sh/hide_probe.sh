#!/system/bin/sh
# Device-side before/after probe for the modhide + mstd modules.
#
# Pushes nothing and builds nothing: run it on the device, with the .ko files
# already in /data/local/tmp. Every channel is sampled before load and after
# hide, so the output is the Stage-B evidence table (12 rows, one per channel).
#
# Usage:  adb shell su -c 'sh /data/local/tmp/hide_probe.sh'
#
# Requires root (uid 0) and a kernel that accepts the module (vermagic + CRC
# + GKI symbol protection). Nothing here writes outside /data/local/tmp.
set -u

DIR=${DIR:-/data/local/tmp}
KO_MH=$DIR/modhide.ko
KO_AM=$DIR/mstd.ko
OUT=$DIR/hide_probe.txt

log() { echo "$*" | tee -a "$OUT"; }

# channel <id> <label> <command>: prints "id<TAB>label<TAB>hit|miss<TAB>detail"
channel() {
	id=$1; label=$2; shift 2
	out=$(sh -c "$*" 2>/dev/null)
	if [ -n "$out" ]; then hit=hit; else hit=miss; fi
	printf '%s\t%s\t%s\t%s\n' "$id" "$label" "$hit" "$(echo "$out" | head -n1 | cut -c1-60)" | tee -a "$OUT"
}

snapshot() {
	tag=$1
	log "== $tag (uname -r: $(uname -r))"
	channel 01 "lsmod"              "lsmod | grep -E '^(modhide|mstd)\b'"
	channel 02 "/proc/modules"      "grep -E '^(modhide|mstd) ' /proc/modules"
	channel 03 "/sys/module"        "ls -d /sys/module/modhide /sys/module/mstd 2>/dev/null"
	channel 04 "/proc/kallsyms"     "grep -m1 -E '\[(modhide|mstd)\]' /proc/kallsyms"
	channel 05 "sysfs refcnt"       "cat /sys/module/modhide/refcnt /sys/module/mstd/refcnt 2>/dev/null"
	channel 06 "/proc/misc"         "grep -E ' (modhide|mstd|appmem)$' /proc/misc"
	channel 07 "/sys/class/misc"    "ls /sys/class/misc 2>/dev/null | grep -E '^(modhide|mstd|appmem)$'"
	channel 08 "/dev node"          "ls -l /dev/modhide /dev/mstd /dev/appmem 2>/dev/null"
	channel 09 "dmesg tail"         "dmesg | grep -iE 'modhide|mstd|appmem' | tail -n1"
	channel 10 "vmallocinfo"        "grep -iE 'modhide|mstd' /proc/vmallocinfo"
	channel 11 "modules.disabled"   "cat /proc/sys/kernel/modules_disabled 2>/dev/null | grep 1"
	channel 12 "tainted"            "cat /proc/sys/kernel/tainted 2>/dev/null"
	log ""
}

[ "$(id -u)" = 0 ] || { echo "need root" >&2; exit 2; }
[ -f "$KO_MH" ] || { echo "missing $KO_MH" >&2; exit 2; }
: > "$OUT"

snapshot BEFORE

log "== loading mstd.ko (hide_on_load=1 scrub_on_hide=1)"
insmod "$KO_AM" hide_on_load=1 scrub_on_hide=1 devname=mstd || { log "insmod mstd FAILED: $?"; exit 3; }
sleep 1
snapshot AFTER_MSTD

log "== loading modhide.ko"
insmod "$KO_MH" || { log "insmod modhide FAILED: $?"; exit 4; }
sleep 1
snapshot AFTER_MODHIDE

log "== control plane while hidden: /dev/mstd status"
"$DIR/appmemctl" -d /dev/mstd status 2>&1 | tee -a "$OUT" || true

log ""
log "done — table in $OUT (pull with: adb pull $OUT)"
