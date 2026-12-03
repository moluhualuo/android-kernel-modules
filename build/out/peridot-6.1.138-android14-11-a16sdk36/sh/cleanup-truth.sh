#!/system/bin/sh
rm -f /data/local/tmp/truth.bin /data/local/tmp/from_mstd.bin /data/local/tmp/memtruth.out
echo "--- 残留 .bin ---"
ls /data/local/tmp/*.bin 2>&1 | head -3
echo "--- mstd 状态 ---"
echo -n "  /proc/modules 命中: "; grep -c '^mstd ' /proc/modules
echo -n "  /dev/mstd: "; ls /dev/mstd
echo -n "  taint: "; cat /proc/sys/kernel/tainted
echo -n "  WARNING/Call trace: "; dmesg | grep -icE 'WARNING:|Call trace'