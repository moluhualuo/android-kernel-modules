#!/usr/bin/env bash
# install-6.1.138-android14-11-a16sdk36.sh — 把 peridot-6.1.138-android14-11-a16sdk36 的产物推到设备
#
# 用法：
#   ./install-6.1.138-android14-11-a16sdk36.sh            # 推默认四个模块 + 三个 CLI
#   ./install-6.1.138-android14-11-a16sdk36.sh --all      # 连测量工具一起推
#   ADB=/mnt/e/platform-tools/adb.exe ./install-6.1.138-android14-11-a16sdk36.sh
set -eu
HEX=-6.1.138-android14-11-a16sdk36
HERE=$(cd "$(dirname "$0")/.." && pwd)
ADB=${ADB:-adb}
DEST=/data/local/tmp/appmem$HEX

KO="hello-6.1.138-android14-11-a16sdk36.ko hello_misc-6.1.138-android14-11-a16sdk36.ko modhide-6.1.138-android14-11-a16sdk36.ko mstd-6.1.138-android14-11-a16sdk36.ko"
BIN="appmemctl-6.1.138-android14-11-a16sdk36 appmemscan-6.1.138-android14-11-a16sdk36 bench-6.1.138-android14-11-a16sdk36 memdump-6.1.138-android14-11-a16sdk36 memscan-6.1.138-android14-11-a16sdk36 memtruth-6.1.138-android14-11-a16sdk36 modhidectl-6.1.138-android14-11-a16sdk36"
[ "${1:-}" = "--all" ] && ALL=1 || ALL=0

$ADB shell "su -c 'mkdir -p $DEST && chmod 755 $DEST'"

for f in $KO; do
    $ADB push "$HERE/module/$f" "$DEST/$f" >/dev/null
    echo "  push module/$f"
done
for f in $BIN; do
    case "$f" in
      bench*|memscan*|memtruth*|memdump*) [ $ALL -eq 1 ] || continue ;;
    esac
    $ADB push "$HERE/bin/$f" "$DEST/$f" >/dev/null
    $ADB shell "su -c 'chmod 755 $DEST/$f'"
    echo "  push bin/$f"
done

# 建短名链接，兼容按 mstd.ko / appmemctl 硬编码的既有脚本
$ADB shell "su -c 'cd $DEST && \
  for f in mstd modhide hello hello_misc; do \
    src=\$(ls \$f-6.1.138-android14-11-a16sdk36.ko 2>/dev/null) && [ -n \"\$src\" ] && ln -sf \$src \$f.ko; \
  done; \
  for f in appmemctl modhidectl appmemscan; do \
    src=\$(ls \$f-6.1.138-android14-11-a16sdk36 2>/dev/null) && [ -n \"\$src\" ] && ln -sf \$src \$f; \
  done; \
  ls -l'"

echo
echo "就位：$DEST"
echo "下一步：adb shell su -c 'cd $DEST && ./appmemctl status'"
