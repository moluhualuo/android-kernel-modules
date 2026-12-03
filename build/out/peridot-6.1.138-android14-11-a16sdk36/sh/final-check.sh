#!/system/bin/sh
echo "=== uptime / stability ==="
cat /proc/uptime
echo "--- kernel errors since boot ---"
dmesg | grep -icE 'oops|panic|BUG:|WARNING:|Call trace'
echo "--- last kernel error lines (if any) ---"
dmesg | grep -iE 'oops|panic|BUG:|WARNING:|Call trace' | tail -5
echo
echo "=== modules loaded by us ==="
lsmod | grep -E 'hello|modhide|mstd'
echo "mstd in /proc/modules: $(grep -c mstd /proc/modules)"
echo
echo "=== devices ==="
ls -l /dev/mstd /dev/modhide
echo
echo "=== 2nd selftest (repeatability) ==="
/data/local/tmp/appmemctl -d /dev/mstd selftest 2>&1
echo
echo "=== taint ==="
cat /proc/sys/kernel/tainted
echo
echo "=== modhidectl status ==="
/data/local/tmp/modhidectl status 2>&1
echo "=== appmemctl status ==="
/data/local/tmp/appmemctl -d /dev/mstd status 2>&1