#!/bin/bash
T=/root/kbuild/gki-6.1.138
OUT=/mnt/d/xianmu/nh/android-kernel/build/.kmod-report2.txt
{
echo "=== main.c 1985-2035 ==="
sed -n '1985,2035p' $T/kernel/module/main.c
echo
echo "=== same_magic impl ==="
grep -n -A12 "static bool same_magic\|static inline bool same_magic\|bool same_magic" $T/kernel/module/main.c | head -30
echo
echo "=== signing.c 118-210 ==="
sed -n '118,210p' $T/kernel/module/signing.c
echo
echo "=== gki_module.c ==="
cat $T/kernel/module/gki_module.c
} > $OUT 2>&1
echo done