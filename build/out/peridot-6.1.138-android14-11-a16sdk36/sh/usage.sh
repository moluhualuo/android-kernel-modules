#!/system/bin/sh
D=/data/local/tmp
echo "=== appmemctl usage (no args) ==="
$D/appmemctl
echo
echo "=== appmemscan usage ==="
$D/appmemscan 2>&1 | head -10