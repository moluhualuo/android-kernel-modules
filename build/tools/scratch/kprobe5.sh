#!/bin/bash
T=/root/kbuild/gki-6.1.138
OUT=/mnt/d/xianmu/nh/android-kernel/build/.kmod-report5.txt
{
echo "=== version.c 60-100 ==="
sed -n '60,100p' $T/kernel/module/version.c
echo
echo "=== main.c 1095-1130 ==="
sed -n '1095,1130p' $T/kernel/module/main.c
echo
echo "=== main.c 1265-1295 ==="
sed -n '1265,1295p' $T/kernel/module/main.c
echo
echo "=== check_modstruct_version ==="
grep -n -A20 "int check_modstruct_version\|check_modstruct_version(" $T/kernel/module/version.c | head -40
} > $OUT 2>&1
echo done