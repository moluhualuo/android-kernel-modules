#!/bin/bash
T=/root/kbuild/gki-6.1.138
OUT=/mnt/d/xianmu/nh/android-kernel/build/.kmod-report7.txt
{
echo "=== tree .config: kprobes/trim/sig ==="
grep -E "^CONFIG_(KPROBES|KPROBE_EVENTS|TRIM_UNUSED_KSYMS|UNUSED_KSYMS_WHITELIST|MODULE_SIG_PROTECT|MODVERSIONS|CFI_CLANG|LTO)" $T/.config
echo
echo "=== register_kprobe in Module.symvers? ==="
grep -P "\t(register_kprobe|unregister_kprobe)\t" $T/Module.symvers || echo "NOT EXPORTED in tree symvers"
echo
echo "=== Module.symvers mtime/size ==="
ls -l --time-style=full-iso $T/Module.symvers $T/vmlinux 2>&1
echo
echo "=== kprobes.c exports ==="
grep -n "EXPORT_SYMBOL.*register_kprobe\|EXPORT_SYMBOL.*unregister_kprobe" $T/kernel/kprobes.c
echo
echo "=== android abi symbol list mentions ==="
grep -rn "register_kprobe" $T/android/abi_gki_aarch64* 2>/dev/null | head
} > $OUT 2>&1
echo done