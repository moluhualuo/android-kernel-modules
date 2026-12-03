#!/system/bin/sh
echo "=== uptime / uname ==="
cat /proc/uptime; uname -r
echo
echo "=== /proc/modules 里我们的模块 ==="
grep -E '^(modhide|mstd|hello)' /proc/modules
echo "(以上为空则全部隐藏或未加载)"
echo
echo "=== /dev 下的节点 ==="
ls -l /dev/mstd /dev/modhide 2>&1
echo
echo "=== /sys/module 下 ==="
ls -d /sys/module/mstd /sys/module/modhide 2>&1
echo
echo "=== mstd 是否还能用（读 systemui 堆首 16B）==="
P=$(pidof com.android.systemui | awk '{print $1}')
echo "pid=$P"
/data/local/tmp/appmemctl $P read 0x2000000 16
echo "rc=$?"
echo
echo "=== modhide 守护进程 / pidfile ==="
ls -l /data/local/tmp/.modhide-daemon.pid 2>&1
cat /data/local/tmp/.modhide-daemon.pid 2>&1
ps -A 2>/dev/null | grep -i modhide
echo
echo "=== dmesg 里 modhide 相关（最后 20 条）==="
dmesg | grep -i modhide | tail -20