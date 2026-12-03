#!/system/bin/sh
D=/data/local/tmp
P=$(pidof com.android.systemui | awk '{print $1}')
S=$(awk '$0 ~ /anon:dalvik-main space/ && $2 ~ /rw/ {print $1; exit}' /proc/$P/maps)
A=${S%-*}
# mksh 的 $(( )) 是 32 位，段地址远超 0x7fffffff，必须走 printf / expr
E=$(printf '%d' "0x${S#*-}")
B=$(printf '%d' "0x$A")
SZ=$(expr "$E" - "$B")
echo "target=com.android.systemui pid=$P region=$S size=$(expr "$SZ" / 1048576)MB"
echo
echo "=== 在 512MB dalvik 堆里搜明文关键字 'android.app' ==="
$D/memscan /dev/mstd $P 0x$A $SZ 'android.app' 3
echo
echo "=== 搜 'ActivityManager' ==="
$D/memscan /dev/mstd $P 0x$A $SZ 'ActivityManager' 2
echo
echo "=== 对照组：搜一个不可能存在的串 ==="
$D/memscan /dev/mstd $P 0x$A $SZ 'ZZZ_NOPE_9c3f1b' 1