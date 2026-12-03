#!/system/bin/sh
# test-memtool-live.sh — 在真机上验证 memtool.sh 的 64 位地址处理
#
# 重点：所有段地址都 > 0x7fffffff，如果 shell 用 $(( )) 就会错位。
MT=${MT:-/data/local/tmp/memtool.sh}
P=${1:-}

if [ -z "$P" ]; then
    P=$(pidof surfaceflinger 2>/dev/null)
    [ -n "$P" ] || P=$(pidof system_server 2>/dev/null)
fi
[ -n "$P" ] || { echo "找不到目标进程，传 PID 作为参数"; exit 1; }

echo "=== 目标 PID=$P ($(cat /proc/$P/comm 2>/dev/null)) ==="
echo

echo "--- 1) seg 用十进制输出 ---"
for pat in '[vdso]' 'r-xp'; do
    echo "  模式 '$pat':"
    sh "$MT" seg "$P" "$pat" | sed 's/^/    /'
done
echo

echo "--- 2) segx 用十六进制输出，并与 maps 原文对照 ---"
sh "$MT" segx "$P" '[vdso]' | sed 's/^/  /'
echo "  maps 原文: $(grep -m1 '\[vdso\]' /proc/$P/maps)"
echo

echo "--- 3) dump 一个真实小段（vdso），比对 sha256 ---"
V=$(grep -m1 '\[vdso\]' /proc/$P/maps)
VS=$(echo "$V" | cut -d- -f1)
VE=$(echo "$V" | awk '{split($1,a,"-"); print a[2]}')
VS_D=$(printf '%d' "0x$VS")
VLEN=$(expr "$(printf '%d' "0x$VE")" - "$VS_D")
echo "  vdso: 0x$VS .. 0x$VE, len=$VLEN"

sh "$MT" rd "$P" "0x$VS" "$VLEN" -o /data/local/tmp/.mt.vdso 2>&1 | sed 's/^/    /'
A=$(sha256sum /data/local/tmp/.mt.vdso 2>/dev/null | cut -d' ' -f1)
echo "  memtool sha256: $A"

dd if=/proc/$P/mem of=/data/local/tmp/.proc.vdso bs=1 skip="$VS_D" count="$VLEN" 2>/dev/null
B=$(sha256sum /data/local/tmp/.proc.vdso 2>/dev/null | cut -d' ' -f1)
echo "  /proc  sha256: $B"
[ "$A" = "$B" ] && [ -n "$A" ] && echo "  => 一致 ✅" || echo "  => 不一致 ❌"
echo

echo "--- 4) s 搜字符串并回算虚拟地址 ---"
echo "  vdso 里的特征串："
sh "$MT" s "$P" '[vdso]' 'linux' 2>&1 | head -4 | sed 's/^/    /'
echo

echo "--- 5) 用回算的地址直接读，看内容是否为该字符串 ---"
LINE=$(sh "$MT" s "$P" '[vdso]' 'linux' 2>/dev/null | head -1)
VA=$(echo "$LINE" | sed -n 's/.*虚拟地址 0x\([0-9a-f]*\).*/\1/p')
if [ -n "$VA" ]; then
    echo "  回算地址 0x$VA"
    sh "$MT" rd "$P" "0x$VA" 8 2>&1 | sed 's/^/    hex: /'
    echo "     (hex 转 ASCII 预期含 'linux')"
else
    echo "  没取到地址，跳过"
fi
echo

echo "--- 6) selfcheck ---"
sh "$MT" selfcheck | sed 's/^/  /'

rm -f /data/local/tmp/.mt.vdso /data/local/tmp/.proc.vdso
echo
echo "=== 完成 ==="
