#!/system/bin/sh
# 在设备上以 root 执行；所有复杂逻辑集中在此，避免调用方 quoting。
BEFORE_LSMOD=$(lsmod 2>/dev/null | wc -l)
BEFORE_PROC=$(wc -l < /proc/modules)
BEFORE_SYS=$(ls -d /sys/module/modhide /sys/module/mstd 2>/dev/null | wc -l)
BEFORE_DEV=$(ls -d /dev/modhide /dev/mstd 2>/dev/null | wc -l)
echo "BEFORE lsmod=$BEFORE_LSMOD proc=$BEFORE_PROC sys=$BEFORE_SYS dev=$BEFORE_DEV"
dmesg -c >/dev/null 2>&1

# --- modhide: oracle 优先，失败回落 univ ---
if insmod /data/local/tmp/modhide.ko 2>/dev/null; then
  echo "MODHIDE oracle=ok"
else
  echo "MODHIDE oracle=fail"
  if insmod /data/local/tmp/modhide-univ.ko 2>/dev/null; then echo "MODHIDE univ=ok"; else echo "MODHIDE univ=fail"; fi
fi

# --- mstd: 同上 ---
if insmod /data/local/tmp/mstd.ko 2>/dev/null; then
  echo "MSTD oracle=ok"
else
  echo "MSTD oracle=fail"
  if insmod /data/local/tmp/mstd-univ.ko 2>/dev/null; then echo "MSTD univ=ok"; else echo "MSTD univ=fail"; fi
fi

sleep 1
echo "--- dmesg ---"
dmesg | grep -iE 'modhide|mstd|disagrees|Unknown symbol|no symbol version' | tail -20

echo "--- state ---"
echo "PROC_MODULES=$(grep -cE '^(modhide|mstd)( |$)' /proc/modules)"
echo "SYS_MODULE=$(ls -d /sys/module/modhide /sys/module/mstd 2>/dev/null | wc -l)"
echo "DEV_NODE=$(ls -d /dev/modhide /dev/mstd 2>/dev/null | wc -l)"
echo "TAINTED=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
echo "PROC_MISC=$(grep -cE '^(modhide|mstd)' /proc/misc 2>/dev/null)"

if [ -e /dev/modhide ]; then /data/local/tmp/modhidectl status 2>&1; fi
if [ -e /dev/mstd ];    then /data/local/tmp/appmemctl status 2>&1; fi
