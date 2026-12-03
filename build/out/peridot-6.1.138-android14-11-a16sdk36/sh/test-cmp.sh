#!/system/bin/sh
# test-cmp.sh — 验证 [ -lt ] / [ -gt ] 在 mksh 下的位宽
A=514914045952
B=514922369024
S=536870912

echo "A=$A B=$B (A<B)"
if [ "$A" -lt "$B" ]; then echo "  [ A -lt B ] = true  (正确)"; else echo "  [ A -lt B ] = false (错误：溢出)"; fi
if [ "$A" -gt 0 ]; then echo "  [ A -gt 0 ] = true   (正确)"; else echo "  [ A -gt 0 ] = false  (错误：溢出)"; fi
if [ "$A" -gt "$B" ]; then echo "  [ A -gt B ] = true   (错误)"; else echo "  [ A -gt B ] = false  (正确)"; fi

echo
echo "S=$S vs 0"
if [ "$S" -gt 0 ]; then echo "  [ S -gt 0 ] = true"; else echo "  [ S -gt 0 ] = false"; fi

echo
echo "大数相等比较"
C=514914045952
if [ "$A" -eq "$C" ]; then echo "  [ A -eq C ] = true (正确)"; else echo "  [ A -eq C ] = false (错误)"; fi

echo
echo "=== 结论 ==="
echo "  若以上全为正确，则 test 的比较是 64 位；只有 \$(( )) 是 32 位。"
