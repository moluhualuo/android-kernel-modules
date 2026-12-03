#!/system/bin/sh
D=/data/local/tmp
P=$(pidof com.android.systemui | awk '{print $1}')
S=$(awk '$0 ~ /anon:dalvik-main space/ && $2 ~ /rw/ {print $1; exit}' /proc/$P/maps)
A=${S%-*}
echo "target pid=$P dalvik-main-space=$S"
echo
echo "=== 顺序扫描 32MB（64KB × 512 次，步进 64KB）—— 含未驻留页 fault 开销 ==="
$D/bench /dev/mstd $P 0x$A 65536 512 65536
echo
echo "=== 同一 32MB 再扫一遍（页已驻留，热）==="
$D/bench /dev/mstd $P 0x$A 65536 512 65536
echo
echo "=== 4KB 粒度扫描 4MB（1024 次）—— 小粒度寻址开销 ==="
$D/bench /dev/mstd $P 0x$A 4096 1024 4096