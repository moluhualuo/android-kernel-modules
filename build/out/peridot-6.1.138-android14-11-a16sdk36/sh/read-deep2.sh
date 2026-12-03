#!/system/bin/sh
# 读内存真实性 / 覆盖面 / 边界 / 写回 严谨版（每步校验非空，禁止空对空 PASS）
D=/data/local/tmp
C=$D/appmemctl
DEV=/dev/mstd
P=$(pidof com.android.systemui | awk '{print $1}')
echo "target: com.android.systemui pid=$P"

pick() { awk -v pat="$1" '$0 ~ pat && $2 ~ /rw/ {print $1; exit}' /proc/$P/maps; }

echo
echo "=== [1] rw- 私有堆 (dalvik-main space) 32 bytes ==="
SEG=$(pick 'anon:dalvik-main space')
[ -n "$SEG" ] || { echo "no segment"; exit 1; }
A=${SEG%-*}; DEC=$(printf '%d' "0x$A")
echo "   seg=$SEG  addr=$A  dec=$DEC"
H=$($C -d $DEV $P read 0x$A 32 2>&1 | tr -d '\n')
G=$(dd if=/proc/$P/mem bs=1 skip=$DEC count=32 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "   mstd = $H"
echo "   /mem = $G"
if [ -n "$H" ] && [ -n "$G" ] && [ "$H" = "$G" ]; then echo "   MATCH ($((${#H}/2)) bytes)"; else echo "   MISMATCH"; fi

echo
echo "=== [2] 真 [stack] 段（进程栈顶，含环境/argv 指针）==="
SEG=$(awk '/\[stack\]/ {print $1; exit}' /proc/$P/maps)
echo "   seg=$SEG"
if [ -n "$SEG" ]; then
	A=${SEG%-*}; END=${SEG#*-}
	# 栈顶向下 0x100
	TOP=$(printf '%d' "0x$END"); RD=$((TOP - 256))
	H=$($C -d $DEV $P read $(printf '0x%x' $RD) 64 2>&1 | tr -d '\n')
	G=$(dd if=/proc/$P/mem bs=1 skip=$RD count=64 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
	echo "   mstd = $H"
	echo "   /mem = $G"
	if [ -n "$H" ] && [ -n "$G" ] && [ "$H" = "$G" ]; then echo "   MATCH"; else echo "   MISMATCH"; fi
fi

echo
echo "=== [3] 跨进程独立性：3 个进程同一相对位置的堆首 16 字节 ==="
for n in com.android.systemui com.miui.home system_server; do
	Q=$(pidof $n | awk '{print $1}')
	[ -n "$Q" ] || continue
	S=$(awk '$0 ~ /anon:dalvik-main space/ && $2 ~ /rw/ {print $1; exit}' /proc/$Q/maps)
	[ -n "$S" ] || continue
	X=${S%-*}
	printf '   %-22s pid=%-6s addr=%-12s ' "$n" "$Q" "$X"
	$C -d $DEV $Q read 0x$X 16 2>&1 | tr -d '\n'; echo
done

echo
echo "=== [4] write 回环：改系统 UI 进程堆 4 字节 → /proc 复核 → 还原 ==="
SEG=$(pick 'anon:dalvik-main space')
A=${SEG%-*}; BASE=$(printf '%d' "0x$A"); OFF=$((BASE + 4096))
ORIG=$(dd if=/proc/$P/mem bs=1 skip=$OFF count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "   original @ $A+4096 = [$ORIG]"
if [ -n "$ORIG" ]; then
	$C -d $DEV $P write $(printf '0x%x' $OFF) deadbeef
	AFTER=$(dd if=/proc/$P/mem bs=1 skip=$OFF count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
	echo "   after write      = [$AFTER]"
	[ "$AFTER" = "deadbeef" ] && echo "   WRITE VERIFIED via /proc" || echo "   WRITE NOT OBSERVED"
	$C -d $DEV $P write $(printf '0x%x' $OFF) "$ORIG"
	BACK=$(dd if=/proc/$P/mem bs=1 skip=$OFF count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
	echo "   after restore    = [$BACK]"
	[ -n "$BACK" ] && [ "$BACK" = "$ORIG" ] && echo "   RESTORE VERIFIED" || echo "   RESTORE FAILED"
else
	echo "   could not read original — skipped"
fi

echo
echo "=== [5] 状态 ==="
$C -d $DEV status
echo -n "mstd in /proc/modules: "; grep -c mstd /proc/modules
echo -n "tainted: "; cat /proc/sys/kernel/tainted