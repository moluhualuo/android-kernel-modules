#!/bin/bash
T=/root/kbuild/gki-6.1.138
OUT=/mnt/d/xianmu/nh/android-kernel/build/.kmod-report.txt
{
echo "=== same_magic / check_modinfo ==="
grep -n "same_magic\|version magic\|check_modinfo" $T/kernel/module/main.c | head -20
echo
echo "=== MODULE_SIG_PROTECT refs ==="
grep -rn "MODULE_SIG_PROTECT" $T/kernel/ $T/security/ $T/include/ 2>/dev/null | head -20
echo
echo "=== signing.c ==="
sed -n '1,120p' $T/kernel/module/signing.c
} > $OUT 2>&1
echo done