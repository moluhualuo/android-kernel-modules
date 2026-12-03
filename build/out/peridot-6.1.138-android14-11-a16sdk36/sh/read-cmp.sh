#!/system/bin/sh
# 对照实验：mstd 读内存 vs /proc/PID/mem 直读（同一虚拟地址、同一字节数）
D=/data/local/tmp
PID=$(pidof surfaceflinger)
echo "PID(surfaceflinger) = $PID"

# 取第一个 r-xp 段起点
LINE=$(awk '/r-xp/ {print $1; exit}' /proc/$PID/maps)
ADDR=${LINE%-*}
START=${ADDR%-*}
echo "segment = $LINE"
echo "START   = $START"

DEC=$(printf '%d' "0x$START")
echo "DEC     = $DEC"
echo

echo "--- [A] mstd read (via /dev/mstd) ---"
$D/appmemctl -d /dev/mstd $PID read 0x$START 64
echo "rc=$?"

echo
echo "--- [B] /proc/$PID/mem direct read (dd, root) ---"
dd if=/proc/$PID/mem bs=1 skip=$DEC count=64 2>/dev/null | od -An -tx1 -v
echo "rc=$?"