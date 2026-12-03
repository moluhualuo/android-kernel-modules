#!/system/bin/sh
# test-arith.sh — 验证 Android shell 的整数算术位宽
A=514914045952    # 0x77e344d000
B=507115888640    # 0x7612766000
OFF=8323072

echo "shell: $0"
echo "值 A=$A (期望 0x77e344d000)"
echo
echo "--- \$(( )) 结果 ---"
echo "  \$((A))            = $((A))"
echo "  \$((A+0))          = $((A + 0))"
echo "  \$((A+OFF))        = $((A + OFF))"
echo "  期望 A+OFF         = 514922369024"
echo "  \$((B))            = $((B))"
echo "  期望 B             = 507115888640"
echo

echo "--- 十六进制输出 ---"
echo "  printf %x \$((A))  = $(printf %x $((A)) 2>/dev/null)"
echo "  printf %x A        = $(printf %x $A 2>/dev/null)"
echo

echo "--- awk ---"
echo "  awk %d A       = $(echo "$A" | awk '{printf "%d", $1}')"
echo "  awk %d A+OFF   = $(echo "$A $OFF" | awk '{printf "%d", $1 + $2}')"
echo "  awk %x A       = $(echo "$A" | awk '{printf "%x", $1}')"
echo "  awk hex->dec   = $(echo "77e344d000" | awk '{printf "%d", strtonum("0x" $1)}' 2>/dev/null || echo 'no strtonum')"
echo

echo "--- expr ---"
echo "  expr A + OFF   = $(expr "$A" + "$OFF" 2>&1)"
echo

echo "--- od/printf 大数 ---"
echo "  printf '%d' \"\$A\" = $(printf '%d' "$A" 2>&1)"
echo

echo "--- 结论判定 ---"
R=$(( A ))
if [ "$R" -lt 0 ] 2>/dev/null; then
    echo "  \$(( )) 溢出为负数 → 32 位算术"
else
    echo "  \$((A)) = $R"
fi
echo "  A 的真值 514914045952，若 \$((A)) != 该值即证明位宽不足"
