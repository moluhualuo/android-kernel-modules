#!/system/bin/sh
# 已知真值验证：受控进程自填 1MB → mstd 读同块 → 落盘供外部逐字节比对
D=/data/local/tmp
C=$D/appmemctl
rm -f $D/truth.bin $D/from_mstd.bin $D/memtruth.out

echo "=== 1. 启动受控进程（1MB 确定性填充 + 200ms 心跳）==="
$D/memtruth $D/truth.bin > $D/memtruth.out 2>&1 &
BGPID=$!
sleep 1.0
cat $D/memtruth.out
TPID=$(sed -n 's/^PID=//p' $D/memtruth.out)
TADDR=$(sed -n 's/^ADDR=//p' $D/memtruth.out)
echo "  TPID=$TPID TADDR=$TADDR"
echo -n "  真值文件: "; ls -l $D/truth.bin | awk '{print $5" bytes"}'
echo

echo "=== 2. 确认该段在目标进程 maps 里 ==="
# mksh 的 $(( )) 是 32 位；TADDR 是十进制大数，printf '%x' 直接吃字符串即可
grep -i "$(printf '%x' "$TADDR")" /proc/$TPID/maps | head -2
echo

echo "=== 3. 用 mstd 读同一块 1MB 并落盘 ==="
$D/memdump /dev/mstd $TPID $TADDR 1048576 $D/from_mstd.bin
echo "  rc=$?"
echo -n "  dump 文件: "; ls -l $D/from_mstd.bin | awk '{print $5" bytes"}'
echo

echo "=== 4. 活内存证据：连续 5 次采 offset 0 的计数器（应严格递增）==="
prev=""
i=0
while [ $i -lt 5 ]; do
	V=$($C $TPID read $TADDR 4 2>&1 | tr -d '\n')
	printf '   sample%d = %s\n' $i "$V"
	if [ -n "$prev" ]; then
		if [ "$V" = "$prev" ]; then echo "     ^ 与上次相同（可疑：可能是缓存快照）"; fi
	fi
	prev=$V
	i=$((i+1))
	sleep 0.25
done
echo

echo "=== 5. 通知目标进程自报 hash，再读一次做交叉核对 ==="
kill -USR1 $TPID
sleep 0.5
grep '^PING' $D/memtruth.out | tail -1
echo

echo "=== 6. 退出受控进程 ==="
kill $TPID 2>/dev/null
wait $BGPID 2>/dev/null
echo "done"