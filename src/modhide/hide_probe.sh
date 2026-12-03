#!/usr/bin/env bash
# hide_probe.sh - 采集 module 枚举通道的前后快照
#
#   ./hide_probe.sh <serial> before
#   # ... 在设备上 hide ...
#   ./hide_probe.sh <serial> after
#
# 只读：不加载、不卸载、不改任何设备状态。输出目录 probe-<tag>/ 由调用方保存。
set -u

SERIAL="${1:-}"
TAG="${2:-}"
if [ -z "$SERIAL" ] || [ -z "$TAG" ]; then
	echo "usage: $0 <adb-serial> <tag>" >&2
	exit 2
fi

MOD="${MOD:-modhide}"
OUT="probe-${TAG}"
mkdir -p "$OUT"

sh_dev() {
	# shellcheck disable=SC2086
	adb -s "$SERIAL" shell "$@"
}

run() {
	local name="$1"
	shift
	{
		echo "\$ $*"
		sh_dev "$@" 2>&1
		echo "[exit=$?]"
	} >"$OUT/${name}.txt"
}

sh_dev id >"$OUT/id.txt" 2>&1
run uname uname -r
run proc_modules cat /proc/modules
run proc_misc cat /proc/misc
run proc_devices cat /proc/devices
run kallsyms "grep -c . /proc/kallsyms; grep -n ${MOD} /proc/kallsyms | head -20"
run sys_module "ls -l /sys/module/${MOD} 2>&1; ls /sys/module | wc -l"
run class_misc "ls -l /sys/class/misc/${MOD} 2>&1"
run dev_node "ls -l /dev/${MOD} 2>&1"
run vmallocinfo "grep -c . /proc/vmallocinfo; grep -n -i ${MOD} /proc/vmallocinfo | head -20"
run dmesg "dmesg | grep -i ${MOD} | tail -20"
run lsmod "lsmod | head -5; lsmod | grep -c ${MOD}"
run modinfo "modinfo ${MOD} 2>&1 | head -10"

echo "snapshot written to $OUT"
