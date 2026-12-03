#!/system/bin/sh
# bug 1 验证：detached 的旧实例能否经守护进程 SIGUSR1 恢复
D=/data/local/tmp
CTL=$D/modhidectl-new
echo "=== 恢复前状态 ==="
echo -n "  /sys/module/modhide: "; ls -d /sys/module/modhide 2>&1 | head -1
echo -n "  /dev/modhide:        "; ls -l /dev/modhide 2>&1 | head -1
echo -n "  /proc/modules:       "; grep -c '^modhide ' /proc/modules
echo -n "  daemon:              "; cat $D/.modhide-daemon.pid 2>&1
ps -A 2>/dev/null | grep modhidectl
echo
echo "=== 执行新版 show（应走守护进程）==="
dmesg -c >/dev/null 2>&1
$CTL show
echo "rc=$?"
sleep 0.6
echo
echo "=== 恢复后状态 ==="
echo -n "  /sys/module/modhide: "; ls -d /sys/module/modhide 2>&1 | head -1
echo -n "  /dev/modhide:        "; ls -l /dev/modhide 2>&1 | head -1
echo -n "  /proc/modules:       "; grep -c '^modhide ' /proc/modules
echo -n "  pidfile 还在吗:      "; ls -l $D/.modhide-daemon.pid 2>&1 | head -1
echo -n "  daemon 进程:         "; ps -A 2>/dev/null | grep -c modhidectl
echo
echo "=== 旧实例的 sysfs 组（旧二进制无修复，预期缺 parameters/sections）==="
ls -d /sys/module/modhide/parameters /sys/module/modhide/sections 2>&1
echo
echo "=== 状态 ioctl ==="
$CTL status
echo
echo "=== dmesg ==="
dmesg | tail -8