#!/system/bin/sh
D=/data/local/tmp
P=$(pidof com.android.systemui | awk '{print $1}')
S=$(awk '$0 ~ /anon:dalvik-main space/ && $2 ~ /rw/ {print $1; exit}' /proc/$P/maps)
A=${S%-*}
echo "target pid=$P heap=$A"
echo
echo "=== 单次调用延迟 / 吞吐（页面已驻留，无 exec 开销）==="
$D/bench /dev/mstd $P 0x$A 64 2000
echo
$D/bench /dev/mstd $P 0x$A 4096 2000
echo
$D/bench /dev/mstd $P 0x$A 65536 1000