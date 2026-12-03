#!/system/bin/sh
echo "--- lsmod ---"
lsmod | grep -E 'hello|modhide|mstd'
echo "--- sysfs ---"
ls -d /sys/module/hello /sys/module/hello_misc /sys/module/modhide /sys/module/mstd 2>&1
echo "--- dev ---"
ls -l /dev/modhide /dev/mstd 2>&1
echo "--- coresize ---"
for m in hello hello_misc modhide; do
  printf '%s coresize=%s\n' "$m" "$(cat /sys/module/$m/coresize 2>/dev/null)"
done
echo "--- tainted ---"
cat /proc/sys/kernel/tainted
echo "--- dmesg mod lines ---"
dmesg | grep -iE 'hello|modhide|mstd|module' | tail -10