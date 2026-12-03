#!/system/bin/sh
MOD=$1
echo "PROC_BEFORE=$(wc -l < /proc/modules)"
echo "SYS_BEFORE=$(ls -d /sys/module/* 2>/dev/null | wc -l)"
dmesg -c >/dev/null 2>&1
echo "--- insmod ---"
insmod /data/local/tmp/$MOD.ko
echo "INSMOD_RC=$?"
sleep 1
echo "PROC_AFTER=$(wc -l < /proc/modules)"
echo "DMESG_TAIL:"
dmesg | tail -20
echo "--- lsmod match ---"
lsmod | grep -E 'modhide|mstd' || echo "(no match)"
echo "--- sys/module ---"
ls -d /sys/module/modhide /sys/module/mstd 2>/dev/null || echo "(no dir)"
echo "--- dev ---"
ls -l /dev/modhide /dev/mstd 2>/dev/null || echo "(no node)"
echo "--- misc ---"
grep -E 'modhide|mstd' /proc/misc 2>/dev/null || echo "(no misc entry)"
echo "TAINTED=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
