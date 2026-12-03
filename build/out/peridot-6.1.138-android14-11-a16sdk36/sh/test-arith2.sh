#!/system/bin/sh
# test-arith2.sh — 定位可用的 64 位算术工具
A=514914045952    # 0x77e344d000
H=77e344d000
OFF=8323072
EXP=514922369024

chk() { if [ "$2" = "$3" ]; then echo "  OK    $1 = $2"; else echo "  FAIL  $1 = $2 (期望 $3)"; fi; }

echo "=== 目标: $A + $OFF = $EXP ==="
echo

echo "--- shell \$(( )) ---"
chk 'shell $((A+OFF))' "$((A + OFF))" "$EXP"
echo

echo "--- printf 路径 ---"
p1=$(printf '%d' "$A");            chk "printf '%d' A"            "$p1" "$A"
p2=$(printf '%d' 0x77e344d000);    chk "printf '%d' 0x77e344d000" "$p2" "$A"
p3=$(printf '%x' "$A" 2>/dev/null);chk "printf '%x' A"            "$p3" "$H"
p4=$(printf '%d' 0x7fffffffff 2>/dev/null); echo "  printf '%d' 0x7fffffffff = $p4 (期望 549755813887)"
echo

echo "--- expr ---"
e1=$(expr "$A" + "$OFF" 2>&1);      chk "expr A + OFF"           "$e1" "$EXP"
e2=$(expr 0x77e344d000 + 0 2>&1);   echo "  expr 0x77e344d000 + 0 = $e2"
e3=$(expr "$A" \* 1 2>&1);          chk "expr A * 1"             "$e3" "$A"
echo

echo "--- awk ---"
a1=$(echo "$A $OFF" | awk '{printf "%d", $1 + $2}');  chk "awk A+OFF"        "$a1" "$EXP"
a2=$(echo "$A" | awk '{printf "%x", $1}');            chk "awk hex(A)"       "$a2" "$H"
a3=$(echo "$H" | awk '{
    n = 0
    h = tolower($1)
    for (i = 1; i <= length(h); i++) {
        c = substr(h, i, 1)
        v = index("0123456789abcdef", c) - 1
        if (v < 0) continue
        n = n * 16 + v
    }
    printf "%d", n
}');                                                   chk "awk hex2dec(H)"   "$a3" "$A"
a4=$(echo "$A" | awk '{
    d = $1; s = ""
    if (d == 0) { print "0"; exit }
    while (d > 0) { r = d % 16; s = substr("0123456789abcdef", r + 1, 1) s; d = int(d / 16) }
    printf "%s", s
}');                                                   chk "awk dec2hex(A)"   "$a4" "$H"
echo

echo "--- od ---"
o1=$(echo "$A" | od -An -tu8 2>/dev/null | tr -d ' '); echo "  od -tu8 A = $o1"
echo

echo "--- 边界：2^39 / 2^40 ---"
b1=$(expr 549755813887 + 1 2>&1); echo "  expr 2^39-1+1 = $b1 (期望 549755813888 = 0x8000000000)"
b2=$(echo "549755813887 1" | awk '{printf "%d", $1 + $2}'); echo "  awk  2^39-1+1 = $b2"
b3=$(printf '%d' 0x8000000000 2>/dev/null); echo "  printf 0x8000000000 = $b3"
echo

echo "=== 结论 ==="
echo "  可用的 64 位算术：awk / expr"
echo "  \$(( )) 不可用（32 位有符号，0x77e344d000 变 -482029568）"
