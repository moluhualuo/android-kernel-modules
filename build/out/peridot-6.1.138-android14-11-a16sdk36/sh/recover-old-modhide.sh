#!/system/bin/sh
echo "=== 清 dmesg 基线 ==="
dmesg -c >/dev/null 2>&1
echo
echo "=== 用 daemon 恢复旧 modhide ==="
/data/local/tmp/modhidectl show
echo "rc=$?"
sleep 0.5
echo
echo "=== 恢复后状态 ==="
echo -n "/sys/module/modhide: "; ls -d /sys/module/modhide 2>&1
echo -n "parameters 组: "; ls -d /sys/module/modhide/parameters 2>&1
echo -n "sections 组:   "; ls -d /sys/module/modhide/sections 2>&1
echo -n "/proc/modules 命中: "; grep -c '^modhide ' /proc/modules
echo -n "/dev/modhide: "; ls -l /dev/modhide 2>&1
echo
echo "=== daemon 是否退出 ==="
ps -A 2>/dev/null | grep -i modhidectl
echo
echo "=== 现在卸载旧 modhide（预期会 WARN：旧版本没有 group 恢复修复）==="
rmmod modhide
echo "rc=$?"
sleep 0.5
echo
echo "=== 旧版 WARN 计数（基线）==="
echo -n "WARNING/Call trace 命中: "
dmesg | grep -icE 'WARNING:|Call trace'
dmesg | grep -iE 'sysfs group|WARNING:' | head -6