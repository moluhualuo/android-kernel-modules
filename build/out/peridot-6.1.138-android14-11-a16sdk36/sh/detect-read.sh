#!/system/bin/sh
# detect-read.sh — 实测「读内存动作」对目标进程的可见性
#
# 对同一个静止目标，分别用两条路径读同样多的字节：
#   A) mstd           appmemctl PID dump ADDR LEN
#   B) /proc/PID/mem  dd if=/proc/PID/mem iflag=skip_bytes
# 每次前后抓目标的 /proc/PID/stat 与 status 关键字段，比较差值。
#
# 目标程序用 probe_target（mmap 8MB + mlock + 全量 touch，之后只 pause()），
# 页全驻留，所以任何 min_flt / RSS 变化都只能来自外部读取。
#
# 注意：地址算术全部走 awk/expr — mksh 的 $(( )) 是 32 位，0x77e344d000 会变负数。

CTL=${CTL:-/data/local/tmp/appmemctl}
TGT=${TGT:-/data/local/tmp/probe_target}
MODE=${MODE:-hot}
ROUNDS=${ROUNDS:-50}
LEN=8388608
TMP=/data/local/tmp/.detect-read

# ---- 抓目标的可见状态，输出一行 7 个字段 ----
snap() {
    _p=$1
    _min=$(awk '{print $10}' /proc/$_p/stat 2>/dev/null)
    _maj=$(awk '{print $12}' /proc/$_p/stat 2>/dev/null)
    _rss=$(awk '/^VmRSS:/{print $2}' /proc/$_p/status 2>/dev/null)
    _hwm=$(awk '/^VmHWM:/{print $2}' /proc/$_p/status 2>/dev/null)
    _trc=$(awk '/^TracerPid:/{print $2}' /proc/$_p/status 2>/dev/null)
    _st=$(awk '{print $3}' /proc/$_p/stat 2>/dev/null)
    _pg=$(awk '/^pgfault /{print $2}' /proc/vmstat 2>/dev/null)
    echo "${_min:-NA} ${_maj:-NA} ${_rss:-NA} ${_hwm:-NA} ${_trc:-NA} ${_st:-NA} ${_pg:-NA}"
}

# $1=before 串 $2=after 串 $3=标签
report() {
    _b=$1; _a=$2; _lbl=$3
    set -- $_b
    b_min=$1; b_maj=$2; b_rss=$3; b_hwm=$4; b_trc=$5; b_st=$6; b_pg=$7
    set -- $_a
    a_min=$1; a_maj=$2; a_rss=$3; a_hwm=$4; a_trc=$5; a_st=$6; a_pg=$7
    # expr 结果为 0 时退出码是 1（POSIX），不能用 || 判失败
    d() {
        case "$1$2" in *NA*) echo NA; return ;; esac
        _r=$(expr "$2" - "$1" 2>/dev/null)
        echo "${_r:-NA}"
    }
    echo "  min_flt    $b_min -> $a_min   (Δ $(d "$b_min" "$a_min"))   <- 目标是次缺页"
    echo "  maj_flt    $b_maj -> $a_maj   (Δ $(d "$b_maj" "$a_maj"))"
    echo "  VmRSS      ${b_rss}kB -> ${a_rss}kB   (Δ $(d "$b_rss" "$a_rss") kB)"
    echo "  VmHWM      ${b_hwm}kB -> ${a_hwm}kB"
    echo "  TracerPid  $b_trc -> $a_trc"
    echo "  state      '$b_st' -> '$a_st'"
    echo "  pgfault全局 $b_pg -> $a_pg   (Δ $(d "$b_pg" "$a_pg"))"
}

echo "================ 环境 ================"
echo "内核: $(uname -r)"
echo "/proc/modules 里 mstd 条数: $(grep -c mstd /proc/modules)"
echo "/proc/misc: $(grep -w mstd /proc/misc || echo 无)"
$CTL status 2>/dev/null | sed 's/^/  /'
echo "tainted=$(cat /proc/sys/kernel/tainted)"

# ---- 起目标 ----
rm -f "$TMP".out
"$TGT" "$MODE" > "$TMP".out 2>&1 &
BGPID=$!
for i in 1 2 3 4 5 6 7 8 9 10; do
    [ -s "$TMP".out ] && break
    sleep 0.2
done
LINE=$(head -1 "$TMP".out)
echo
echo "================ 目标 ================"
echo "$LINE"
PID=$(echo "$LINE" | sed -n 's/.*PID=\([0-9][0-9]*\).*/\1/p')
ADDR=$(echo "$LINE" | sed -n 's/.*ADDR=\([0-9][0-9]*\).*/\1/p')
[ -n "$PID" ] && [ -n "$ADDR" ] || { echo "目标没起来"; cat "$TMP".out; exit 1; }
ADDRHX=$(printf %x "$ADDR" 2>/dev/null)
[ -n "$ADDRHX" ] || ADDRHX=$ADDR
echo "解析: PID=$PID ADDR=$ADDR (0x$ADDRHX) LEN=$LEN MODE=$MODE"
grep -F "$ADDRHX" /proc/$PID/maps | head -2 | sed 's/^/  /'

sleep 1

# ================= A) mstd =================
echo
echo "================ A) mstd 读 $ROUNDS 轮 × $((LEN/1048576)) MB = $(( ROUNDS * LEN / 1048576 )) MB ================"
B=$(snap $PID)
i=0; err=0; firsterr=
while [ $i -lt "$ROUNDS" ]; do
    if ! o=$("$CTL" "$PID" dump "$ADDR" "$LEN" 2>&1 >/dev/null); then
        err=$((err+1))
        [ -z "$firsterr" ] && firsterr=$o
    fi
    i=$((i + 1))
done
A=$(snap $PID)
report "$B" "$A" mstd
echo "  dump 失败次数: $err / $ROUNDS"
[ -n "$firsterr" ] && echo "  首个错误: $firsterr"

# ================= B) /proc/PID/mem =================
echo
echo "================ B) /proc/PID/mem 读 $ROUNDS 轮 × $((LEN/1048576)) MB ================"
sleep 1
B=$(snap $PID)
i=0; err=0; firsterr=
while [ $i -lt "$ROUNDS" ]; do
    if ! o=$(dd if=/proc/$PID/mem of=/dev/null bs=65536 skip="$ADDR" count="$LEN" \
              iflag=skip_bytes,count_bytes 2>&1); then
        err=$((err+1))
        [ -z "$firsterr" ] && firsterr=$(echo "$o" | tail -2 | tr '\n' ' ')
    fi
    i=$((i + 1))
done
A=$(snap $PID)
report "$B" "$A" proc
echo "  dd 失败次数: $err / $ROUNDS"
[ -n "$firsterr" ] && echo "  首个错误: $firsterr"

# ================= C) 目标可见字段 =================
echo
echo "================ C) 目标 status ================"
head -3 /proc/$PID/status 2>/dev/null | sed 's/^/    /'
echo "  SigQ: $(awk '/^SigQ:/{print $2, $3}' /proc/$PID/status 2>/dev/null)"
echo "  SigPnd: $(awk '/^SigPnd:/{print $2}' /proc/$PID/status 2>/dev/null)"
echo "  ShdPnd: $(awk '/^ShdPnd:/{print $2}' /proc/$PID/status 2>/dev/null)"

echo
echo "================ D) 目标存活 ================"
if [ -d /proc/$PID ]; then
    echo "  存活，state=$(awk '{print $3}' /proc/$PID/stat 2>/dev/null)"
else
    echo "  目标已消失"
fi

echo
echo "================ E) 收尾 ================"
kill -TERM $PID 2>/dev/null
sleep 0.3
[ -d /proc/$PID ] && kill -9 $PID 2>/dev/null
wait $BGPID 2>/dev/null
rm -f "$TMP".out
echo "  目标已退出"

echo
echo "================ 判读 ================"
echo "  * min_flt/maj_flt 经 mm_account_fault 记在**调用者**（appmemctl / dd）头上"
echo "  * TracerPid 走 mm_access() 而非 ptrace_attach()，两条路径都不变"
echo "  * VmRSS 变化 = 页被 fault in；目标已 mlock 时应为 0"
echo "  * state 应保持 'S'"
