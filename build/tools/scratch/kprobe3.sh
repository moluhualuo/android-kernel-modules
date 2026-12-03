#!/bin/bash
T=/root/kbuild/gki-6.1.138
OUT=/mnt/d/xianmu/nh/android-kernel/build/.kmod-report3.txt
{
echo "=== main.c 2790-2860 (protected export gate) ==="
sed -n '2790,2860p' $T/kernel/module/main.c
echo
echo "=== same_magic definition ==="
grep -rn -A10 "same_magic" $T/include/linux/vermagic.h 2>/dev/null
echo
echo "=== protected exports header ==="
ls -l $T/include/generated/gki_module_protected_exports.h $T/include/generated/gki_module_unprotected.h 2>&1
head -8 $T/include/generated/gki_module_protected_exports.h 2>/dev/null
} > $OUT 2>&1
echo done