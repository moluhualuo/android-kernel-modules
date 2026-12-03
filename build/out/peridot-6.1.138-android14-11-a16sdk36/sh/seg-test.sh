#!/system/bin/sh
P=$(pidof com.android.systemui | awk '{print $1}')
echo "target pid=$P"
echo "--- 段权限统计 ---"
awk '{print $2}' /proc/$P/maps | sort | uniq -c | sort -rn
echo "--- execute-only (--xp) 段 ---"
grep -E '^[0-9a-f]+-[0-9a-f]+ --xp' /proc/$P/maps | head -5
echo "--- 找一个 --xp 段做读测试 ---"
L=$(grep -E '^[0-9a-f]+-[0-9a-f]+ --xp' /proc/$P/maps | head -1)
echo "seg=$L"
if [ -n "$L" ]; then
	A=${L%%-*}
	echo "reading 0x$A"
	/data/local/tmp/appmemctl $P read 0x$A 16
	echo "rc=$?"
fi