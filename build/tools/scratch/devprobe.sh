#!/system/bin/sh
MOD=$1
LOG=/data/local/tmp/probe-$MOD.log
: > "$LOG"
{
  echo "=== start $(date) mod=$MOD ==="
  echo "KERNEL=$(uname -r)"
  echo "PROC_BEFORE=$(wc -l < /proc/modules)"
  echo "SYS_BEFORE=$(ls -d /sys/module/* 2>/dev/null | wc -l)"
} >> "$LOG" 2>&1

dmesg -c >/dev/null 2>&1
echo "--- insmod ---" >> "$LOG"
insmod /data/local/tmp/$MOD.ko >> "$LOG" 2>&1
echo "INSMOD_RC=$?" >> "$LOG"

sleep 3
{
  echo "PROC_AFTER=$(wc -l < /proc/modules)"
  echo "--- dmesg tail ---"
  dmesg | tail -40
  echo "--- lsmod ---"
  lsmod | grep -E 'modhide|mstd|hello' || echo "(no match)"
  echo "--- sys/module ---"
  ls -d /sys/module/modhide /sys/module/mstd /sys/module/hello 2>/dev/null || echo "(none)"
  echo "--- dev nodes ---"
  ls -l /dev/modhide /dev/mstd 2>/dev/null || echo "(none)"
  echo "--- misc ---"
  grep -E 'modhide|mstd' /proc/misc 2>/dev/null || echo "(none)"
  echo "TAINTED=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
  echo "=== done $(date) ==="
} >> "$LOG" 2>&1
