#!/system/bin/sh
# 读内存功能最终验收：正确性 / 写回 / 边界 / 吞吐，一次跑完
D=/data/local/tmp
C=$D/appmemctl
DEV=/dev/mstd
pass=0; fail=0
chk() { if [ "$2" = "$3" ]; then echo "  PASS  $1"; pass=$((pass+1)); else echo "  FAIL  $1 (got '$2' want '$3')"; fail=$((fail+1)); fi; }

P=$(pidof com.android.systemui | awk '{print $1}')
S=$(awk '$0 ~ /anon:dalvik-main space/ && $2 ~ /rw/ {print $1; exit}' /proc/$P/maps)
A=${S%-*}; BASE=$(printf '%d' "0x$A")
echo "target=com.android.systemui pid=$P region=$S"
echo

echo "### A. 读字节级等价（32B）"
H=$($C -d $DEV $P read 0x$A 32 2>&1 | tr -d '\n')
G=$(dd if=/proc/$P/mem bs=1 skip=$BASE count=32 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "  mstd = $H"
echo "  /mem = $G"
chk "mstd 与 /proc/PID/mem 一致" "$([ -n "$H" ] && [ "$H" = "$G" ] && echo Y)" "Y"
echo

echo "### B. 私有大页读（64KB = 单次上限）"
H2=$($C -d $DEV $P read 0x$A 65536 2>&1 | tr -d '\n' | head -c 64)
G2=$(dd if=/proc/$P/mem bs=1 skip=$BASE count=65536 2>/dev/null | head -c 32 | od -An -tx1 -v | tr -d ' \n')
echo "  mstd 前32B = $(echo $H2 | head -c 64)"
echo "  /mem 前32B = $G2"
chk "64KB 首 32B 一致" "$([ "$(echo $H2 | head -c 64)" = "$G2" ] && echo Y)" "Y"
echo

echo "### C. 跨进程独立性（同地址 0x$A 首 16B）"
U1=$($C -d $DEV $P read 0x$A 16 2>&1 | tr -d '\n')
Q2=$(pidof com.miui.home | awk '{print $1}')
U2=$($C -d $DEV $Q2 read 0x$A 16 2>&1 | tr -d '\n')
Q3=$(pidof system_server | awk '{print $1}')
U3=$($C -d $DEV $Q3 read 0x$A 16 2>&1 | tr -d '\n')
echo "  systemui      = $U1"
echo "  miui.home     = $U2"
echo "  system_server = $U3"
chk "三进程内容互不相同" "$([ "$U1" != "$U2" ] && [ "$U2" != "$U3" ] && [ "$U1" != "$U3" ] && echo Y)" "Y"
echo

echo "### D. 写回闭环（+4096 改 4B → /proc 复核 → 还原）"
# mksh 的 $(( )) 是 32 位，BASE 是 0x7... 以上的地址，必须走 expr
OFF=$(expr "$BASE" + 4096)
ORIG=$(dd if=/proc/$P/mem bs=1 skip=$OFF count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "  原值=[$ORIG]"
$C -d $DEV $P write "$OFF" deadbeef >/dev/null 2>&1
AFTER=$(dd if=/proc/$P/mem bs=1 skip=$OFF count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "  写后=[$AFTER]"
chk "写入被 /proc 观测到" "$AFTER" "deadbeef"
$C -d $DEV $P write "$OFF" "$ORIG" >/dev/null 2>&1
BACK=$(dd if=/proc/$P/mem bs=1 skip=$OFF count=4 2>/dev/null | od -An -tx1 -v | tr -d ' \n')
echo "  还原=[$BACK]"
chk "还原成功" "$BACK" "$ORIG"
echo

echo "### E. 边界（全部应被拒）"
chk "未映射 0x1" "$($C $P read 0x1 16 >/dev/null 2>&1; echo $?)" "1"
chk "非规范地址" "$($C $P read 0x0000ffffffffffff 16 >/dev/null 2>&1; echo $?)" "1"
chk "内核地址" "$($C $P read 0xffffffc0095d8158 16 >/dev/null 2>&1; echo $?)" "1"
chk "长度 65537" "$($C $P read 0x$A 65537 >/dev/null 2>&1; echo $?)" "2"
chk "长度 0" "$($C $P read 0x$A 0 >/dev/null 2>&1; echo $?)" "2"
chk "不存在的 pid" "$($C 999999 read 0x$A 16 >/dev/null 2>&1; echo $?)" "1"
echo

echo "### F. 吞吐（单进程内循环）"
$D/bench $DEV $P 0x$A 65536 2000 2>&1 | tail -1
$D/bench $DEV $P 0x$A 65536 8192 65536 2>&1 | tail -1
echo

echo "### G. 状态"
$C -d $DEV status
echo -n "  /proc/modules 命中 mstd: "; grep -c '^mstd ' /proc/modules
echo -n "  /dev/mstd: "; ls /dev/mstd 2>/dev/null | wc -l
echo -n "  taint: "; cat /proc/sys/kernel/tainted
echo -n "  WARNING/Call trace: "; dmesg | grep -icE 'WARNING:|Call trace'
echo
echo "================ pass=$pass fail=$fail ================"
[ "$fail" = "0" ] && echo "ALL GREEN" || echo "HAS FAILURES"