#!/system/bin/sh
echo "=== 匹配 oops|panic|BUG:|Call trace 的行 ==="
dmesg | grep -inE 'oops|panic|BUG:|Call trace' | tail -20
echo
echo "=== 最近 25 行 dmesg ==="
dmesg | tail -25