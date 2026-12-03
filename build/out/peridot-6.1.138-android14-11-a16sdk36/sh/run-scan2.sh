#!/system/bin/sh
D=/data/local/tmp
P=$(pidof com.android.systemui | awk '{print $1}')
S=$(awk '$0 ~ /anon:dalvik-main space/ && $2 ~ /rw/ {print $1; exit}' /proc/$P/maps)
A=${S%-*}
echo "=== 全堆扫描：$S (512MB) ==="
$D/bench /dev/mstd $P 0x$A 65536 8192 65536
echo
echo "=== 同一 region 在不同进程的 checksum（内容必须不同）==="
for n in com.android.systemui com.miui.home system_server; do
	Q=$(pidof $n | awk '{print $1}')
	[ -n "$Q" ] || continue
	SS=$(awk '$0 ~ /anon:dalvik-main space/ && $2 ~ /rw/ {print $1; exit}' /proc/$Q/maps)
	[ -n "$SS" ] || continue
	X=${SS%-*}
	printf '%-22s ' "$n"
	$D/bench /dev/mstd $Q 0x$X 65536 64 65536 | tail -1
done