#!/usr/bin/env bash
#
# single-load.sh — 单独加载一个模块并逐步诊断（分步定位用）。
#
# 与 verify-on-device.sh 的区别：一次只碰一个 .ko，加载后立刻采样，
# 便于把「哪一步导致异常」钉死。若 insmod 后设备掉线，说明该 .ko 触发了内核
# panic/死机，下次就换另一个变体（univ）单独试。
#
# 用法：
#   ADB=E:/platform-tools/adb.exe bash single-load.sh <SERIAL> modhide        # oracle 版
#   ADB=E:/platform-tools/adb.exe bash single-load.sh <SERIAL> modhide-univ   # 空 __versions 版
#   ADB=E:/platform-tools/adb.exe bash single-load.sh <SERIAL> mstd
#   ADB=E:/platform-tools/adb.exe bash single-load.sh <SERIAL> mstd-univ
#   ADB=E:/platform-tools/adb.exe bash single-load.sh <SERIAL> --unload       # 卸载两个模块
#
set -u

ADB=${ADB:-adb}
SERIAL=${1:?usage: single-load.sh SERIAL MODULE|-~unload}
MOD=${2:?usage: single-load.sh SERIAL MODULE}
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

say "0. 连通性"
A get-state >/dev/null 2>&1 || { "$ADB" connect "$SERIAL" >/dev/null 2>&1; sleep 2; }
A get-state >/dev/null 2>&1 && ok "设备在线" || { bad "设备不可达"; exit 2; }
info "kernel: $(S 'uname -r' | tr -d '\r')"

# ---------------------------------------------------------------- 卸载模式
if [ "$MOD" = "--unload" ]; then
  say "卸载 modhide + mstd"
  S "rmmod mstd 2>&1; echo mstd_rc=\$?" | tr -d '\r'
  S "rmmod modhide 2>&1; echo modhide_rc=\$?" | tr -d '\r'
  say "结果"
  info "$(S 'wc -l < /proc/modules' | tr -d '\r') 行 /proc/modules"
  exit 0
fi

KO="$MOD.ko"
say "1. 推送 $KO"
[ -f "$DIST/$KO" ] || { bad "本地缺 $DIST/$KO"; exit 2; }
A push "$DIST/$KO" "$TMP/$KO" >/dev/null 2>&1 && ok "$KO ($(wc -c < "$DIST/$KO") B)" || { bad "push 失败"; exit 2; }

say "2. 生成设备侧单步检查脚本"
cat > "$HERE/.single.sh" <<'DEV'
#!/system/bin/sh
MOD=$1
echo "PROC_BEFORE=$(wc -l < /proc/modules)"
echo "SYS_BEFORE=$(ls -d /sys/module/* 2>/dev/null | wc -l)"
dmesg -c >/dev/null 2>&1
echo "--- insmod ---"
insmod /data/local/tmp/$MOD.ko
echo "INSMOD_RC=$?"
sleep 1
echo "PROC_AFTER=$(wc -l < /proc/modules)"
echo "DMESG_TAIL:"
dmesg | tail -20
echo "--- lsmod match ---"
lsmod | grep -E 'modhide|mstd' || echo "(no match)"
echo "--- sys/module ---"
ls -d /sys/module/modhide /sys/module/mstd 2>/dev/null || echo "(no dir)"
echo "--- dev ---"
ls -l /dev/modhide /dev/mstd 2>/dev/null || echo "(no node)"
echo "--- misc ---"
grep -E 'modhide|mstd' /proc/misc 2>/dev/null || echo "(no misc entry)"
echo "TAINTED=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
DEV
A push "$(cygpath -m "$HERE/.single.sh")" "$TMP/single.sh" >/dev/null 2>&1 && ok "single.sh 已推送" || { bad "single.sh 推送失败"; exit 2; }
S "chmod 755 $TMP/single.sh" >/dev/null 2>&1

say "3. 加载 $KO 并采样"
OUT=$(S "sh $TMP/single.sh $MOD" 2>&1 | tr -d '\r')
printf '%s\n' "$OUT"

say "4. 设备是否仍然在线"
if A get-state >/dev/null 2>&1; then
  ok "设备在线（未因 insmod 掉线）"
else
  bad "设备已掉线 —— 该 .ko 触发了内核 panic/死机"
  exit 3
fi

say "5. 结论"
case "$OUT" in
  *"INSMOD_RC=0"*) ok "$KO 加载成功" ;;
  *"INSMOD_RC="*)   bad "$KO 加载失败（见 DMESG_TAIL）" ;;
esac
case "$OUT" in
  *"disagrees about version"*) bad "CRC 不匹配 —— 该变体对这台设备不适用" ;;
  *"no symbol version"*)       info "空 __versions 路线的预期警告" ;;
  *"Unknown symbol"*)          bad "设备未导出该符号" ;;
esac