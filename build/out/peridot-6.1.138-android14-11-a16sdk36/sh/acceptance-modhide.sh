#!/system/bin/sh
# 最终验收：新版 modhide.ko + 新版 modhidectl，完整 detach 往返，要求 WARN=0
D=/data/local/tmp
CTL=$D/modhidectl-new
KO=$D/modhide.ko
pass=0; fail=0
chk() { if [ "$2" = "$3" ]; then echo "  PASS  $1 ($2)"; pass=$((pass+1)); else echo "  FAIL  $1 (got '$2' want '$3')"; fail=$((fail+1)); fi; }

echo "############ 阶段 A：全新加载 ############"
dmesg -c >/dev/null 2>&1
insmod $KO; echo "  insmod rc=$?"
sleep 0.4
chk "sysfs 根目录存在" "$(ls -d /sys/module/modhide 2>/dev/null | wc -l)" "1"
chk "parameters 组" "$(ls -d /sys/module/modhide/parameters 2>/dev/null | wc -l)" "1"
chk "sections 组" "$(ls -d /sys/module/modhide/sections 2>/dev/null | wc -l)" "1"
chk "/proc/modules 可见" "$(grep -c '^modhide ' /proc/modules)" "1"
chk "/dev/modhide 存在" "$(ls /dev/modhide 2>/dev/null | wc -l)" "1"

echo
echo "############ 阶段 B：hide --scrub --detach ############"
$CTL -d /dev/modhide hide --scrub --detach; echo "  rc=$?"
sleep 0.5
chk "sysfs 目录消失" "$(ls -d /sys/module/modhide 2>/dev/null | wc -l)" "0"
chk "/proc/modules 不可见" "$(grep -c '^modhide ' /proc/modules)" "0"
chk "/dev/modhide 已摘除" "$(ls /dev/modhide 2>/dev/null | wc -l)" "0"
chk "kallsyms 无痕迹" "$(grep -c '\[modhide\]' /proc/kallsyms)" "0"
chk "pidfile 已写" "$(ls $D/.modhide-daemon.pid 2>/dev/null | wc -l)" "1"
chk "daemon 存活" "$(ps -A 2>/dev/null | grep -c modhidectl)" "1"
DPID=$(cat $D/.modhide-daemon.pid 2>/dev/null)
echo "  daemon pid=$DPID"

echo
echo "############ 阶段 C：show 经 daemon 恢复 ############"
$CTL show; echo "  rc=$?"
sleep 0.8
chk "sysfs 根目录回来" "$(ls -d /sys/module/modhide 2>/dev/null | wc -l)" "1"
chk "parameters 组回来" "$(ls -d /sys/module/modhide/parameters 2>/dev/null | wc -l)" "1"
chk "sections 组回来" "$(ls -d /sys/module/modhide/sections 2>/dev/null | wc -l)" "1"
chk "/proc/modules 回来" "$(grep -c '^modhide ' /proc/modules)" "1"
chk "/dev/modhide 重建" "$(ls /dev/modhide 2>/dev/null | wc -l)" "1"
chk "pidfile 已清" "$(ls $D/.modhide-daemon.pid 2>/dev/null | wc -l)" "0"
chk "daemon 已退出" "$(ps -A 2>/dev/null | grep -c modhidectl)" "0"
$CTL -d /dev/modhide status
echo

echo "############ 阶段 D：rmmod ############"
rmmod modhide; echo "  rc=$?"
sleep 0.6
chk "完全卸载" "$(grep -c '^modhide ' /proc/modules)" "0"

echo
echo "############ 阶段 E：全程 WARN 检查 ############"
N=$(dmesg | grep -icE 'WARNING:|Call trace|sysfs group')
chk "WARNING/Call trace/sysfs group 计数" "$N" "0"
if [ "$N" != "0" ]; then dmesg | grep -iE 'sysfs group|WARNING:|Call trace' | head -10; fi

echo
echo "############ 阶段 F：mstd 不受影响 ############"
P=$(pidof com.android.systemui | awk '{print $1}')
chk "mstd 仍在隐藏态" "$(grep -c '^mstd ' /proc/modules)" "0"
chk "/dev/mstd 在" "$(ls /dev/mstd 2>/dev/null | wc -l)" "1"
$D/appmemctl $P read 0x2000000 16; echo "  读 systemui 堆 rc=$?"
chk "taint 未变" "$(cat /proc/sys/kernel/tainted)" "5636"

echo
echo "================ 结果：pass=$pass fail=$fail ================"
[ "$fail" = "0" ] && echo "ALL GREEN" || echo "HAS FAILURES"