#!/system/bin/sh
D=/data/local/tmp

echo "=== A. kallsyms residue (module still in memory) ==="
echo -n "mstd symbols: "; grep -c '\[mstd\]' /proc/kallsyms
grep '\[mstd\]' /proc/kallsyms | head -3

echo
echo "=== B. modhide hide/show cycle ==="
echo "-- before: lsmod --"
lsmod | grep modhide
echo "-- modhidectl hide --"
$D/modhidectl hide 2>&1; echo "rc=$?"
sleep 1
echo "-- after hide: lsmod --"
lsmod | grep modhide; echo "(empty = hidden)"
echo "-- after hide: /sys/module/modhide --"
ls -d /sys/module/modhide 2>&1
echo "-- after hide: /dev/modhide --"
ls -l /dev/modhide 2>&1
echo "-- status --"
$D/modhidectl status 2>&1
echo "-- modhidectl show --"
$D/modhidectl show 2>&1; echo "rc=$?"
sleep 1
echo "-- after show: lsmod --"
lsmod | grep modhide
echo "-- after show: /sys/module/modhide --"
ls -d /sys/module/modhide 2>&1
echo "-- status --"
$D/modhidectl status 2>&1

echo
echo "=== C. mstd selftest ==="
$D/appmemctl -d /dev/mstd selftest 2>&1; echo "rc=$?"

echo
echo "=== D. taint / dmesg ==="
cat /proc/sys/kernel/tainted
dmesg | grep -iE 'mstd|modhide' | tail -8