#!/system/bin/sh
D=/data/local/tmp
C=$D/appmemctl
echo "=== why the three zygote children share the same 4KB? ==="
for n in system_server com.miui.home com.android.systemui; do
	P=$(pidof $n | awk '{print $1}')
	echo "--- $n pid=$P"
	awk '$1=="71190000-71447000" || NR<=3 {print "   " $0}' /proc/$P/maps | head -4
done

echo
echo "=== read a rw- data segment (real runtime data, not shared code) ==="
P=$(pidof com.android.systemui | awk '{print $1}')
echo "-- heap segment --"
S=$(awk '/rw-p/ && /\[heap\]/ {print $1; exit}' /proc/$P/maps)
echo "   seg=$S"
A=${S%-*}; DEC=$(printf '%d' "0x$A")
echo -n "   mstd : "; $C -d /dev/mstd $P read 0x$A 32
echo -n "   /mem : "; dd if=/proc/$P/mem bs=1 skip=$DEC count=32 2>/dev/null | od -An -tx1 -v | tr -d '\n'; echo

echo
echo "=== read stack (r--/rw- [stack]), 64 bytes ==="
S=$(awk '/\[stack\]/ {print $1; exit}' /proc/$P/maps)
A=${S%-*}; DEC=$(printf '%d' "0x$A")
echo "   seg=$S"
H=$($C -d /dev/mstd $P read 0x$A 64)
G=$(dd if=/proc/$P/mem bs=1 skip=$DEC count=64 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "   mstd md5 = $(printf '%s' "$H" | md5sum | cut -d' ' -f1)"
echo "   /mem md5 = $(printf '%s' "$G" | md5sum | cut -d' ' -f1)"
echo "   mstd first 32 hex = $(printf '%s' "$H" | cut -c1-32)"

echo
echo "=== write test: flip 4 bytes in systemui heap, verify via /proc, restore ==="
A2=$(awk '/rw-p/ && /\[heap\]/ {print $1; exit}' /proc/$P/maps)
BASE=${A2%-*}
B2=$(( $(printf '%d' "0x$BASE") + 128 ))
ORIG=$(dd if=/proc/$P/mem bs=1 skip=$B2 count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "   original @ +128 = $ORIG"
$C -d /dev/mstd $P write 0x$(printf '%x' $B2) deadbeef
AFTER=$(dd if=/proc/$P/mem bs=1 skip=$B2 count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "   after write     = $AFTER"
$C -d /dev/mstd $P write 0x$(printf '%x' $B2) "$ORIG"
BACK=$(dd if=/proc/$P/mem bs=1 skip=$B2 count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "   after restore   = $BACK"
[ "$BACK" = "$ORIG" ] && echo "   RESTORED OK" || echo "   RESTORE MISMATCH"