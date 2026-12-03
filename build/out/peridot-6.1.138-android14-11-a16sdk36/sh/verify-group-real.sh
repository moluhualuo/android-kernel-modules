#!/system/bin/sh
echo "=== 组内容核实（真组还是空目录）==="
echo "--- /sys/module/modhide/parameters ---"
ls -l /sys/module/modhide/parameters 2>&1
echo "--- /sys/module/modhide/sections 前 5 项 ---"
ls /sys/module/modhide/sections 2>&1 | head -5
echo "--- 读一个 section 值验证可访问 ---"
S=$(ls /sys/module/modhide/sections 2>/dev/null | head -1)
echo "section=$S"
cat "/sys/module/modhide/sections/$S" 2>&1
echo
echo "=== 决定性测试：这个旧实例 rmmod 还 WARN 吗 ==="
dmesg -c >/dev/null 2>&1
rmmod modhide
echo "rc=$?"
sleep 0.6
N=$(dmesg | grep -icE 'WARNING:|Call trace')
echo "  WARNING/Call trace 命中 = $N"
if [ "$N" != "0" ]; then
	echo "  --- 命中详情 ---"
	dmesg | grep -iE 'sysfs group|WARNING:|Call trace' | head -10
else
	echo "  PASS: 旧实例 rmmod 也无 WARN"
fi
echo
echo "=== 残留检查 ==="
grep -c '^modhide ' /proc/modules
ls -d /sys/module/modhide /dev/modhide 2>&1
cat /proc/sys/kernel/tainted