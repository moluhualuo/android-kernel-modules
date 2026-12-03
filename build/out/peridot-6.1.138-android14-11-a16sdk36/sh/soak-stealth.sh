#!/system/bin/sh
# 长期可用性 + 收尾清理
# devname 从 /data/adb/mstd/devname 读取（由 load-stealth.sh 生成并落盘）；
# 传位置参数可覆盖：sh soak-stealth.sh <name>
T=/data/adb/mstd/tools
STATE=/data/adb/mstd/devname
NAME=z8k2vq
if [ $# -ge 1 ] && [ -n "$1" ]; then
	NAME=$1
elif [ -s "$STATE" ]; then
	NAME=$(tr -d ' \r\n' < "$STATE")
fi
D=/dev/$NAME
echo "devname=$NAME  dev=$D"

echo "===== 1. 连续 5 次操作（证明不是一次性） ====="
P=$(pidof system_server)
i=1
while [ $i -le 5 ]; do
	OUT=$("$T/appmemctl" -d $D "$P" read 0x02000000 16 2>&1)
	echo "  round $i: $OUT"
	i=$((i + 1))
done

echo ""
echo "===== 2. selftest 再来一次 ====="
"$T/appmemctl" -d $D selftest 2>&1 | tail -4

echo ""
echo "===== 3. 状态 ====="
"$T/appmemctl" -d $D status 2>&1

echo ""
echo "===== 4. 稳定性 ====="
echo "oops=$(dmesg | grep -icE 'oops|panic|BUG:|Call trace')"
echo "taint=$(cat /proc/sys/kernel/tainted)"
echo "modules=$(grep -c . /proc/modules)"

echo ""
echo "===== 5. 清理 /data/local/tmp ====="
rm -f /data/local/tmp/rp.sh /data/local/tmp/v.sh /data/local/tmp/sp /data/local/tmp/deploy-file.sh
echo "tmp entries: $(ls -A /data/local/tmp | wc -l)"
ls -A /data/local/tmp
