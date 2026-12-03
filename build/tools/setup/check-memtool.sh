#!/usr/bin/env bash
# check-memtool.sh — 在 WSL 里用多种 POSIX shell 校验 memtool.sh 的语法
set -u
cd "$(dirname "$0")/../../out/peridot-6.1.138-android14-11-a16sdk36/sh" || exit 1
F=memtool.sh
echo "文件: $(pwd)/$F  ($(wc -l < "$F") 行)"
rc=0
for sh in dash "busybox sh" "bash --posix"; do
    out=$($sh -n "$F" 2>&1)
    if [ -z "$out" ]; then
        echo "  OK    $sh -n"
    else
        echo "  FAIL  $sh -n"
        echo "$out" | head -5 | sed 's/^/        /'
        rc=1
    fi
done
exit $rc
