#!/system/bin/sh
echo "=== 卸载探针模块，只留 mstd ==="
for m in modhide hello_misc hello; do
	printf 'rmmod %-12s ' "$m"
	rmmod $m 2>&1
	echo "rc=$?"
done
echo
echo "=== 当前 /proc/modules 里我们残留的 ==="
grep -cE '^(modhide|hello|mstd) ' /proc/modules
echo
echo "=== 设备节点 ==="
ls -l /dev/mstd /dev/modhide 2>&1
echo
echo "=== 内核错误计数 ==="
dmesg | grep -icE 'oops|panic|BUG:|Call trace'
echo
echo "=== mstd 仍可用（隐藏状态下读 systemui 堆首 16B）==="
P=$(pidof com.android.systemui | awk '{print $1}')
/data/local/tmp/appmemctl $P read 0x2000000 16
echo "rc=$?"