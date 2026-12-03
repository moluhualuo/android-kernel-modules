#!/system/bin/sh
T=/data/adb/mstd/tools

echo "===== tmp 残留 ====="
ls -A /data/local/tmp
rm -f /data/local/tmp/sp /data/local/tmp/deploy-file.sh /data/local/tmp/v.sh
echo "after: $(ls -A /data/local/tmp | wc -l) entries"

echo ""
echo "===== app 视角完整输出 ====="
"$T/statprobe" --uid 10123 --con u:r:untrusted_app:s0
