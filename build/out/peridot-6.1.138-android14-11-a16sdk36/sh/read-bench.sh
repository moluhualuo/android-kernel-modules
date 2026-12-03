#!/system/bin/sh
# mstd 读内存的精度 / 覆盖面 / 边界 / 吞吐实测
D=/data/local/tmp
C=$D/appmemctl
DEV=/dev/mstd

cmp_proc() {
	NAME=$1
	LEN=$2
	PID=$(pidof "$NAME" 2>/dev/null)
	if [ -z "$PID" ]; then
		echo "[$NAME] not running"
		return
	fi
	PID=$(echo "$PID" | awk '{print $1}')
	SEG=$(awk '/r-xp/ {print $1; exit}' /proc/$PID/maps)
	START=${SEG%-*}
	DEC=$(printf '%d' "0x$START")

	A=$($C -d $DEV $PID read 0x$START $LEN 2>&1 | tr -d '\n')
	B=$(dd if=/proc/$PID/mem bs=1 skip=$DEC count=$LEN 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
	HA=$(printf '%s' "$A" | md5sum | cut -d' ' -f1)
	HB=$(printf '%s' "$B" | md5sum | cut -d' ' -f1)
	NA=${#A}
	NB=${#B}
	echo "[$NAME] pid=$PID seg=$SEG len=$LEN"
	echo "   mstd : $NA hex chars  md5=$HA"
	echo "   /mem : $NB hex chars  md5=$HB"
	if [ "$HA" = "$HB" ] && [ "$NA" = "$NB" ] && [ "$NA" -gt 0 ]; then
		echo "   MATCH (byte-identical)"
	else
		echo "   DIFF"
	fi
}

echo "=== 1. byte-exact comparison vs /proc/PID/mem (4096 bytes) ==="
cmp_proc surfaceflinger 4096
echo
cmp_proc system_server 4096
echo
cmp_proc com.miui.home 4096
echo
cmp_proc com.android.systemui 4096

echo
echo "=== 2. boundary: unmapped / bad addresses ==="
PID=$(pidof surfaceflinger | awk '{print $1}')
echo -n "read 0x1 (unmapped):        "; $C -d $DEV $PID read 0x1 16 2>&1; echo "  rc=$?"
echo -n "read 0xdead0000 (unmapped): "; $C -d $DEV $PID read 0xdead0000 16 2>&1; echo "  rc=$?"
echo -n "read 65537 (>64K cap):      "; $C -d $DEV $PID read 0x0 65537 2>&1 | head -1; echo "  rc=$?"
echo -n "read pid 999999 (no such):  "; $C -d $DEV 999999 read 0x1 16 2>&1; echo "  rc=$?"

echo
echo "=== 3. throughput (64KB per ioctl, 40 iterations) ==="
START=$(awk '/r-xp/ {print $1; exit}' /proc/$PID/maps)
S=${START%-*}
T0=$(date +%s%N)
i=0
while [ $i -lt 40 ]; do
	$C -d $DEV $PID read 0x$S 65536 > /dev/null 2>&1 || echo "iter $i failed"
	i=$((i+1))
done
T1=$(date +%s%N)
MS=$(( (T1 - T0) / 1000000 ))
TOTAL=$(( 40 * 65536 ))
echo "read $TOTAL bytes in ${MS} ms  =>  $(awk "BEGIN{printf \"%.2f\", $TOTAL/$MS/1000}") MB/s (includes exec+open overhead per call)"

echo
echo "=== 4. kallsyms still clean / device alive ==="
echo -n "mstd in /proc/modules: "; grep -c mstd /proc/modules
cat /proc/sys/kernel/tainted