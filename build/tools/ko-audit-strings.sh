#!/bin/sh
# 检查某个 .ko 里有没有危险字符串残留。用法: ko-audit-strings.sh <.ko>
f="$1"
if [ -z "$f" ]; then
	echo "usage: $0 <.ko>"
	exit 2
fi
for pat in vfs_statx hide_paths kretprobe am_statx; do
	n=$(strings -a "$f" | grep -c "$pat")
	echo "$pat: $n"
done
