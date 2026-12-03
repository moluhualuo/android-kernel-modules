#!/system/bin/sh
# modhide sysfs group 恢复修复的验证：hide → show → rmmod 全程无 WARN
D=/data/local/tmp
CTL=$D/modhidectl
echo "=== 1. 基线：卸载旧实例（若有），清 dmesg ==="
rmmod modhide 2>/dev/null
dmesg -c >/dev/null 2>&1
echo
echo "=== 2. insmod ==="
insmod $D/modhide.ko
echo "rc=$?"
sleep 0.3
echo "--- /sys/module/modhide 内容 ---"
ls /sys/module/modhide
echo "--- sections 组存在? ---"
ls /sys/module/modhide/sections 2>&1 | head -3
echo
echo "=== 3. hide --scrub --detach ==="
$CTL -d /dev/modhide hide --scrub --detach 2>&1 || $CTL hide 2>&1
echo "rc=$?"
echo "--- /sys/module/modhide 应消失 ---"
ls -d /sys/module/modhide 2>&1
echo "--- /proc/modules 命中数 ---"
grep -c '^modhide ' /proc/modules
echo
echo "=== 4. show ==="
$CTL -d /dev/modhide show 2>&1
echo "rc=$?"
echo "--- 根目录 ---"
ls -d /sys/module/modhide 2>&1
echo "--- 关键：parameters / sections 组是否回来 ---"
ls -d /sys/module/modhide/parameters 2>&1
ls -d /sys/module/modhide/sections 2>&1
echo "--- /proc/modules 命中数 ---"
grep -c '^modhide ' /proc/modules
echo
echo "=== 5. rmmod ==="
rmmod modhide
echo "rc=$?"
sleep 0.3
echo
echo "=== 6. dmesg 里的 WARNING / Call trace ==="
dmesg | grep -inE 'WARNING|Call trace|sysfs group|cut here' | head -20
echo "--- 计数 ---"
dmesg | grep -icE 'WARNING:|Call trace'
echo
echo "=== 7. tainted ==="
cat /proc/sys/kernel/tainted