#!/system/bin/sh
echo "--- 我们的模块在 modules 链表里（应为 0）---"
grep -cE '^(modhide|hello)' /proc/modules
echo "--- /dev/mstd ---"
ls -l /dev/mstd
echo "--- mstd 读 systemui 堆 ---"
P=$(pidof com.android.systemui | awk '{print $1}')
/data/local/tmp/appmemctl $P read 0x2000000 16
echo "rc=$?"
echo "--- taint ---"
cat /proc/sys/kernel/tainted
echo "--- WARNING/Call trace 计数 ---"
dmesg | grep -icE 'WARNING:|Call trace'
echo "--- uptime ---"
cat /proc/uptime