#!/usr/bin/env bash
#
# probe-bg.sh — 后台加载模块 + 结果落盘，专门对付「insmod 后 adb 就掉线」的现象。
#
# 背景（实测）：insmod 后 adb over WiFi 的连接会断，但 ping 仍通（TTL=64），
# 说明**内核没有崩**，断的是 adbd 这条链路。因此所有结果必须由设备侧自己写盘，
# 断线后重连再读日志 —— 不能依赖 adb shell 的 stdout 回传。
#
# 用法：
#   bash probe-bg.sh <SERIAL> hello          # 加载 hello.ko
#   bash probe-bg.sh <SERIAL> --read hello   # 只读上次日志
#   bash probe-bg.sh <SERIAL> --unload       # 卸载
#
set -u

ADB=${ADB:-adb}
SERIAL=${1:?usage: probe-bg.sh SERIAL MODULE|--read MODULE|--unload}
ARG=${2:?usage: probe-bg.sh SERIAL MODULE|--read MODULE|--unload}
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
A get-state >/dev/null 2>&1 && ok "设备在线" || { bad "设备不可达：$SERIAL"; exit 2; }

# ---------------------------------------------------------------- 只读模式
if [ "$ARG" = "--read" ]; then
  MOD=$3
  say "读取 /data/local/tmp/probe-$MOD.log"
  S "cat $TMP/probe-$MOD.log 2>/dev/null || echo NO_LOG_FILE" | tr -d '\r'
  exit 0
fi

if [ "$ARG" = "--unload" ]; then
  say "卸载"
  S "rmmod mstd 2>&1; rmmod modhide 2>&1; rmmod hello_misc 2>&1; rmmod hello 2>&1; echo done" | tr -d '\r'
  info "$(S 'wc -l < /proc/modules' | tr -d '\r') 行 /proc/modules"
  exit 0
fi

MOD=$ARG

# ---------------------------------------------------------------- 推送
say "1. 推送 $MOD.ko"
[ -f "$DIST/$MOD.ko" ] || { bad "本地缺 $DIST/$MOD.ko"; exit 2; }
A push "$DIST/$MOD.ko" "$TMP/$MOD.ko" >/dev/null 2>&1 && ok "$MOD.ko" || { bad "push 失败"; exit 2; }

say "2. 生成并推送设备侧落盘脚本"
cat > "$HERE/.devprobe.sh" <<'DEV'
#!/system/bin/sh
MOD=$1
LOG=/data/local/tmp/probe-$MOD.log
: > "$LOG"
{
  echo "=== start $(date) mod=$MOD ==="
  echo "KERNEL=$(uname -r)"
  echo "PROC_BEFORE=$(wc -l < /proc/modules)"
  echo "SYS_BEFORE=$(ls -d /sys/module/* 2>/dev/null | wc -l)"
} >> "$LOG" 2>&1

dmesg -c >/dev/null 2>&1
echo "--- insmod ---" >> "$LOG"
insmod /data/local/tmp/$MOD.ko >> "$LOG" 2>&1
echo "INSMOD_RC=$?" >> "$LOG"

sleep 3
{
  echo "PROC_AFTER=$(wc -l < /proc/modules)"
  echo "--- dmesg tail ---"
  dmesg | tail -40
  echo "--- lsmod ---"
  lsmod | grep -E 'modhide|mstd|hello' || echo "(no match)"
  echo "--- sys/module ---"
  ls -d /sys/module/modhide /sys/module/mstd /sys/module/hello 2>/dev/null || echo "(none)"
  echo "--- dev nodes ---"
  ls -l /dev/modhide /dev/mstd 2>/dev/null || echo "(none)"
  echo "--- misc ---"
  grep -E 'modhide|mstd' /proc/misc 2>/dev/null || echo "(none)"
  echo "TAINTED=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
  echo "=== done $(date) ==="
} >> "$LOG" 2>&1
DEV
A push "$(cygpath -m "$HERE/.devprobe.sh")" "$TMP/devprobe.sh" >/dev/null 2>&1 && ok "devprobe.sh 已推送" || { bad "push 失败"; exit 2; }
S "chmod 755 $TMP/devprobe.sh" >/dev/null 2>&1

# ---------------------------------------------------------------- 后台触发
say "3. 同步执行（脚本自己写盘；adbd 若中断，文件仍在设备上）"
S "sh $TMP/devprobe.sh $MOD" 2>&1 | tr -d '\r' | tail -5
info "日志路径 /data/local/tmp/probe-$MOD.log"

say "4. 读取日志"
if A get-state >/dev/null 2>&1; then
  S "cat $TMP/probe-$MOD.log 2>/dev/null || echo NO_LOG_FILE" | tr -d '\r'
else
  bad "adb 已断开 —— 设备可能仍活着（先 ping 确认）；重连后执行："
  info "bash probe-bg.sh <新SERIAL> --read $MOD"
fi