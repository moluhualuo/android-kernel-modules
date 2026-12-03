#!/system/bin/sh
# 验证 sysfs group 恢复修复（bug 2）：hide(不 detach) → show → rmmod，WARN 必须为 0
D=/data/local/tmp
CTL=$D/modhidectl
echo "=== 0. 清 dmesg 基线 ==="
dmesg -c >/dev/null 2>&1
echo
echo "=== 1. 安装新编译的 modhide.ko（含 mh_restore_sysfs_groups）==="
insmod $D/modhide.ko
echo "rc=$?"
sleep 0.4
echo
echo "=== 2. 全新加载状态 ==="
echo -n "  /sys/module/modhide: "; ls -d /sys/module/modhide 2>&1 | head -1
echo -n "  parameters 组: "; ls -d /sys/module/modhide/parameters 2>&1 | head -1
echo -n "  sections 组:   "; ls -d /sys/module/modhide/sections 2>&1 | head -1
echo -n "  /proc/modules: "; grep -c '^modhide ' /proc/modules
echo -n "  /dev/modhide:  "; ls -l /dev/modhide 2>&1 | head -1
echo
echo "=== 3. hide --scrub（不 detach，保留控制节点）==="
$CTL -d /dev/modhide hide --scrub --no-daemon
echo "rc=$?"
sleep 0.3
echo -n "  /sys/module/modhide: "; ls -d /sys/module/modhide 2>&1 | head -1
echo -n "  /proc/modules: "; grep -c '^modhide ' /proc/modules
echo -n "  /dev/modhide:  "; ls -l /dev/modhide 2>&1 | head -1
$CTL -d /dev/modhide status
echo
echo "=== 4. show ==="
$CTL -d /dev/modhide show
echo "rc=$?"
sleep 0.4
echo -n "  /sys/module/modhide: "; ls -d /sys/module/modhide 2>&1 | head -1
echo -n "  parameters 组: "; ls -d /sys/module/modhide/parameters 2>&1 | head -1
echo -n "  sections 组:   "; ls -d /sys/module/modhide/sections 2>&1 | head -1
echo -n "  /proc/modules: "; grep -c '^modhide ' /proc/modules
$CTL -d /dev/modhide status
echo
echo "=== 5. rmmod（关键步骤：旧版在这里 WARN）==="
rmmod modhide
echo "rc=$?"
sleep 0.5
echo -n "  /proc/modules: "; grep -c '^modhide ' /proc/modules
echo -n "  /dev/modhide:  "; ls -d /dev/modhide 2>&1 | head -1
echo
echo "=== 6. 判定：WARNING / Call trace 计数 ==="
N=$(dmesg | grep -icE 'WARNING:|Call trace')
echo "  命中 = $N"
if [ "$N" = "0" ]; then echo "  PASS: sysfs group 恢复修复生效"; else echo "  FAIL:"; dmesg | grep -iE 'sysfs group|WARNING:|Call trace' | head -12; fi
echo
echo "=== 7. taint ==="
cat /proc/sys/kernel/tainted