#!/system/bin/sh
echo "--- before ---"
lsmod | grep -E 'hello|modhide|mstd'
echo "--- rmmod mstd ---"
rmmod mstd; echo "rc=$?"
echo "--- rmmod modhide ---"
rmmod modhide; echo "rc=$?"
echo "--- rmmod hello_misc ---"
rmmod hello_misc; echo "rc=$?"
echo "--- rmmod hello ---"
rmmod hello; echo "rc=$?"
echo "--- after ---"
lsmod | grep -E 'hello|modhide|mstd'
ls -l /dev/mstd /dev/modhide 2>&1
echo "--- dmesg tail ---"
dmesg | tail -15
echo "TAINTED=$(cat /proc/sys/kernel/tainted)"