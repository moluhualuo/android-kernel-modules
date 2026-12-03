#!/system/bin/sh
echo "=== [464.0, 464.3] 区间完整 dmesg ==="
dmesg | awk -F'[][]' '{ t=$2+0; if (t>=463.9 && t<=464.4) print }' | head -60