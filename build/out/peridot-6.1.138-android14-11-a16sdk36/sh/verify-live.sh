#!/system/bin/sh
echo "=== 1. mstd self-hide check ==="
echo "-- /proc/modules --"
grep -c mstd /proc/modules
echo "-- lsmod --"
lsmod | grep mstd; echo "(empty above = hidden)"
echo "-- /sys/module/mstd --"
ls -d /sys/module/mstd 2>&1
echo "-- /dev/mstd --"
ls -l /dev/mstd 2>&1
echo
echo "=== 2. kernel-visible modules count ==="
wc -l < /proc/modules
echo
echo "=== 3. mstd device works (appmemctl status) ==="
/data/local/tmp/appmemctl -d /dev/mstd status 2>&1
echo "rc=$?"
echo
echo "=== 4. modhide device works (modhidectl status) ==="
/data/local/tmp/modhidectl status 2>&1
echo "rc=$?"
echo
echo "=== 5. taint ==="
cat /proc/sys/kernel/tainted