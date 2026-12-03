#!/usr/bin/env bash
#
# verify-on-device.sh — 设备连接后的一键上机验证（v2，设备侧脚本化以避开 quoting 问题）。
#
# 前置：build/dist 下已有 modhide.ko / mstd.ko / *-univ.ko，设备已 root。
#
# 用法：
#   ADB=E:/platform-tools/adb.exe bash verify-on-device.sh [SERIAL]
#
# 设计要点：
#   * 所有设备侧逻辑写进 devcheck.sh 再 push 执行 —— 避免 adb shell "su -c '...'" 的
#     管道/括号/引号被 sh 二次解析（v1 的 grep -cE '^(a|b) ' 就是这样报 syntax error 的）。
#   * push 的源路径必须是 Windows 风格（D:/...），因为脚本已设 MSYS_NO_PATHCONV=1，
#     MSYS 的 /d/... 不会被转换成 D:\...。
#   * Git Bash 不带 strings(1)，vermagic 用 grep -a 提取。
#
set -u

ADB=${ADB:-adb}
SERIAL=${1:-192.168.31.175:33593}
DIST=${DIST:-$(cd "$(dirname "$0")/../module" && pwd)}
TMP=/data/local/tmp
HERE=$(cd "$(dirname "$0")" && pwd)

export MSYS_NO_PATHCONV=1
export MSYS2_ARG_CONV_EXCL='*'

say()  { printf '\n=== %s ===\n' "$*"; }
ok()   { printf '  [OK]   %s\n' "$*"; }
bad()  { printf '  [FAIL] %s\n' "$*"; }
info() { printf '  %s\n' "$*"; }

A() { "$ADB" -s "$SERIAL" "$@"; }
S() { A shell "su -c '$*'"; }

# ---------------------------------------------------------------- 1. 连通性
say "1. 设备连通性"
if ! A get-state >/dev/null 2>&1; then
  "$ADB" connect "$SERIAL" >/dev/null 2>&1
  sleep 2
fi
if ! A get-state >/dev/null 2>&1; then
  bad "设备不可达：$SERIAL"; exit 2
fi
ok "设备在线"
info "kernel : $(S 'uname -r' | tr -d '\r')"
info "root   : $(S 'id' | tr -d '\r' | head -1)"
info "adb    : $("$ADB" version | head -1)"

# ---------------------------------------------------------------- 2. vermagic
say "2. vermagic 一致性"
KVER=$(S 'uname -r' | tr -d '\r')
VM=$(grep -a -o 'vermagic=[^ ]*' "$DIST/modhide.ko" 2>/dev/null | head -1 | cut -d= -f2-)
info "ko vermagic : ${VM:-<读取失败>}"
info "device      : $KVER"
case "$VM" in
  "$KVER"*) ok "vermagic 前缀一致" ;;
  "")       bad "无法读取 ko vermagic（dist 路径错误？）" ;;
  *)        bad "vermagic 不一致，加载必然失败" ;;
esac

# ---------------------------------------------------------------- 3. 推送
say "3. 推送产物"
for f in modhide.ko mstd.ko modhide-univ.ko mstd-univ.ko modhidectl appmemctl appmemscan hide_probe.sh; do
  [ -f "$DIST/$f" ] || { bad "$f（本地缺文件）"; continue; }
  if A push "$DIST/$f" "$TMP/$f" >/dev/null 2>&1; then ok "$f"; else bad "$f"; fi
done
S "chmod 755 $TMP/modhidectl $TMP/appmemctl $TMP/appmemscan $TMP/hide_probe.sh" >/dev/null 2>&1

# ---------------------------------------------------------------- 4. 设备侧检查脚本
say "4. 生成并推送设备侧检查脚本"
cat > "$HERE/.devcheck.sh" <<'DEV'
#!/system/bin/sh
# 在设备上以 root 执行；所有复杂逻辑集中在此，避免调用方 quoting。
BEFORE_LSMOD=$(lsmod 2>/dev/null | wc -l)
BEFORE_PROC=$(wc -l < /proc/modules)
BEFORE_SYS=$(ls -d /sys/module/modhide /sys/module/mstd 2>/dev/null | wc -l)
BEFORE_DEV=$(ls -d /dev/modhide /dev/mstd 2>/dev/null | wc -l)
echo "BEFORE lsmod=$BEFORE_LSMOD proc=$BEFORE_PROC sys=$BEFORE_SYS dev=$BEFORE_DEV"
dmesg -c >/dev/null 2>&1

# --- modhide: oracle 优先，失败回落 univ ---
if insmod /data/local/tmp/modhide.ko 2>/dev/null; then
  echo "MODHIDE oracle=ok"
else
  echo "MODHIDE oracle=fail"
  if insmod /data/local/tmp/modhide-univ.ko 2>/dev/null; then echo "MODHIDE univ=ok"; else echo "MODHIDE univ=fail"; fi
fi

# --- mstd: 同上 ---
if insmod /data/local/tmp/mstd.ko 2>/dev/null; then
  echo "MSTD oracle=ok"
else
  echo "MSTD oracle=fail"
  if insmod /data/local/tmp/mstd-univ.ko 2>/dev/null; then echo "MSTD univ=ok"; else echo "MSTD univ=fail"; fi
fi

sleep 1
echo "--- dmesg ---"
dmesg | grep -iE 'modhide|mstd|disagrees|Unknown symbol|no symbol version' | tail -20

echo "--- state ---"
echo "PROC_MODULES=$(grep -cE '^(modhide|mstd)( |$)' /proc/modules)"
echo "SYS_MODULE=$(ls -d /sys/module/modhide /sys/module/mstd 2>/dev/null | wc -l)"
echo "DEV_NODE=$(ls -d /dev/modhide /dev/mstd 2>/dev/null | wc -l)"
echo "TAINTED=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
echo "PROC_MISC=$(grep -cE '^(modhide|mstd)' /proc/misc 2>/dev/null)"

if [ -e /dev/modhide ]; then /data/local/tmp/modhidectl status 2>&1; fi
if [ -e /dev/mstd ];    then /data/local/tmp/appmemctl status 2>&1; fi
DEV
A push "$(cygpath -m "$HERE/.devcheck.sh")" "$TMP/devcheck.sh" >/dev/null 2>&1 && ok "devcheck.sh 已推送" || bad "devcheck.sh 推送失败"
S "chmod 755 $TMP/devcheck.sh" >/dev/null 2>&1

# ---------------------------------------------------------------- 5. 执行
say "5. 设备侧执行（加载 + 采集）"
OUT=$(S "sh $TMP/devcheck.sh" 2>&1 | tr -d '\r')
printf '%s\n' "$OUT"

# ---------------------------------------------------------------- 6. 判定
say "6. 判定"
case "$OUT" in
  *"MODHIDE oracle=ok"*)  ok "modhide.ko 以 oracle CRC 版加载成功（dmesg 干净）" ;;
  *"MODHIDE univ=ok"*)    ok "modhide-univ.ko 加载成功（空 __versions 路线，有 no symbol version 警告）" ;;
  *)                      bad "modhide 两版本均未加载" ;;
esac
case "$OUT" in
  *"MSTD oracle=ok"*)     ok "mstd.ko 以 oracle CRC 版加载成功" ;;
  *"MSTD univ=ok"*)       ok "mstd-univ.ko 加载成功" ;;
  *)                      bad "mstd 两版本均未加载" ;;
esac
case "$OUT" in
  *"TAINTED=0"*)          ok "taint = 0（未染 TAINT_FORCED_MODULE）" ;;
  *"TAINTED="*)           info "$(printf '%s' "$OUT" | grep '^TAINTED=')" ;;
esac
case "$OUT" in
  *"no symbol version"*)  info "dmesg 出现 no symbol version 警告 —— univ 路线预期行为" ;;
esac

say "完成"
info "12 通道 before/after 对比：su -c 'sh /data/local/tmp/hide_probe.sh'"
info "卸载：su -c 'rmmod mstd; rmmod modhide'"