#!/system/bin/sh
# install-device-6.1.138-android14-11-a16sdk36.sh — 设备侧就地整理（重命名 + 短名链接 + 校验）
#
# 在 PC 上跑：
#   adb push sh/install-device-6.1.138-android14-11-a16sdk36.sh /data/local/tmp/
#   adb shell su -c 'sh /data/local/tmp/install-device-6.1.138-android14-11-a16sdk36.sh'
set -u
DEST=/data/local/tmp/appmem-6.1.138-android14-11-a16sdk36
cd "$DEST" 2>/dev/null || { echo "缺少 $DEST，先跑 PC 侧 install"; exit 1; }

echo "=== 短名链接 ==="
for f in mstd modhide hello hello_misc; do
    src=$(ls $f-6.1.138-android14-11-a16sdk36.ko 2>/dev/null | head -1)
    if [ -n "$src" ]; then ln -sf "$src" "$f.ko"; echo "  $f.ko -> $src"; fi
done
for f in appmemctl modhidectl appmemscan; do
    src=$(ls $f-6.1.138-android14-11-a16sdk36 2>/dev/null | head -1)
    if [ -n "$src" ]; then ln -sf "$src" "$f"; chmod 755 "$src"; echo "  $f -> $src"; fi
done
for f in bench memscan memtruth memdump; do
    src=$(ls $f-6.1.138-android14-11-a16sdk36 2>/dev/null | head -1)
    if [ -n "$src" ]; then ln -sf "$src" "$f"; chmod 755 "$src"; echo "  $f -> $src"; fi
done

echo
echo "=== 模块身份核对 ==="
for f in *.ko; do
    [ -L "$f" ] && continue
    printf '%-46s ' "$f"
    strings -a "$f" | grep -m1 '^vermagic=' | cut -c10- || echo "?"
done

echo
echo "=== 当前内核 ==="
uname -r
echo "=== 设备状态 ==="
[ -x ./appmemctl ] && ./appmemctl status 2>&1
