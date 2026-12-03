#!/system/bin/sh
# memtool.sh — 用 mstd 内核模块读写目标进程内存的 shell 前端
#
# 这个脚本自己不碰 ioctl，所有访问都落到 appmemctl（它才是 open(/dev/mstd)
# + ioctl 的那一层）。shell 能做的是：找进程、解析 maps、把 hex 转回二进制、
# 算偏移、比对。分块读取交给 appmemctl dump，不在 shell 里循环。
#
# 用法：
#   memtool.sh pid  <包名|进程名>            按名字找 PID（全部打印）
#   memtool.sh maps <PID> [过滤子串]          列内存段
#   memtool.sh seg  <PID> <段名子串>          打印 "start end len perm path"（十进制）
#   memtool.sh segx <PID> <段名子串>          同上，地址用十六进制
#   memtool.sh rd   <PID> <ADDR> <LEN>        读，stdout 打 hex
#   memtool.sh rd   <PID> <ADDR> <LEN> -o F   读，写二进制到 F（任意长度）
#   memtool.sh wr   <PID> <ADDR> <HEX>        写（HEX 偶数位，1..65536 字节）
#   memtool.sh dump <PID> <段名子串> -o F     整段导出成二进制
#   memtool.sh s    <PID> <段名子串> <字符串>  在段内搜 ASCII，打印虚拟地址
#   memtool.sh st                             模块状态
#   memtool.sh selfcheck                      验证本机 shell 的算术位宽
#
# 环境变量：
#   AMCTL   appmemctl 路径（默认自动找）
#   DEV     misc 设备节点（默认 /dev/mstd）
#
# ★ 关键约束：Android 的 mksh 把 $(( )) 和 test 的整数比较都按 32 位有符号
#   处理。$(( 0x77e344d000 )) 得到 -482029568，[ 514914045952 -gt 0 ] 为假。
#   所以本脚本里地址算术一律走 printf / expr / awk，绝不出现 $((addr + off))。
#
# 硬限制（内核侧，改不了）：
#   * 单次 ioctl 最多 65536 字节 —— appmemctl dump 内部切块
#   * 读不到的地址：没有 VMA、VM_IO/VM_PFNMAP、secretmem、execute-only (--xp) 段
#   * 跨段大范围读会短读 —— 按段分开读

set -u

DEV=${DEV:-/dev/mstd}

# ---------- 找 appmemctl ----------
find_ctl() {
    [ -n "${AMCTL:-}" ] && { echo "$AMCTL"; return 0; }
    for p in /data/local/tmp/appmem*/appmemctl \
             /data/local/tmp/appmemctl \
             /data/local/tmp/memtool/appmemctl; do
        [ -x "$p" ] && { echo "$p"; return 0; }
    done
    c=$(command -v appmemctl 2>/dev/null) && { echo "$c"; return 0; }
    return 1
}

AMCTL=$(find_ctl) || {
    echo "找不到 appmemctl。" >&2
    echo "先部署：adb shell su -c 'mkdir -p /data/local/tmp/appmem' 然后 adb push 进去" >&2
    echo "或设 AMCTL=/path/to/appmemctl" >&2
    exit 2
}

die() { echo "$*" >&2; exit 1; }

# ---------- 64 位算术（绕开 mksh 的 32 位 $(( ))） ----------
# hex/dec 字符串 -> 十进制字符串。toybox printf 走 64 位，已验证到 2^40。
h2d() {
    _r=$(printf '%d' "$1" 2>/dev/null)
    case "$_r" in ''|*[!0-9-]*) echo "$1" ;; *) echo "$_r" ;; esac
}
# 十进制 -> 十六进制（无 0x 前缀）
d2h() {
    _r=$(printf '%x' "$1" 2>/dev/null)
    case "$_r" in ''|*[!0-9a-f]*) echo "$1" ;; *) echo "$_r" ;; esac
}
# 64 位加法；expr 是 64 位，只认十进制
add() {
    _r=$(expr "$1" + "$2" 2>/dev/null)
    case "$_r" in ''|*[!0-9-]*) echo "$1" ;; *) echo "$_r" ;; esac
}
# 64 位减法
sub() {
    _r=$(expr "$1" - "$2" 2>/dev/null)
    case "$_r" in ''|*[!0-9-]*) echo 0 ;; *) echo "$_r" ;; esac
}

# ---------- hex -> binary ----------
# appmemctl 的 read/dump 输出是一行小写 hex，xxd -r -p 正好吃这种格式。
hex2bin() {
    if [ -z "${_H2B:-}" ]; then
        if command -v xxd >/dev/null 2>&1; then _H2B=xxd
        elif /system/bin/toybox xxd -h >/dev/null 2>&1; then _H2B=toybox
        elif command -v busybox >/dev/null 2>&1 && busybox xxd -h >/dev/null 2>&1; then _H2B=busybox
        else _H2B=slow
        fi
    fi
    case $_H2B in
      xxd)      xxd -r -p ;;
      toybox)   /system/bin/toybox xxd -r -p ;;
      busybox)  busybox xxd -r -p ;;
      slow)
        while IFS= read -r line; do
            while [ -n "$line" ]; do
                b=${line%"${line#??}"}
                line=${line#??}
                printf "\\x$b"
            done
        done ;;
    esac
}

# ---------- 段解析 ----------
# 输出 "start_dec end_dec len_dec perm path"
# 用 awk 做 hex->dec（awk 内部是 double，53 位精度，地址最多 39 位，够用）
seg_info() {
    _pid=$1; _pat=$2
    awk -v pat="$_pat" '
        function h2d(h,   i, c, v, n) {
            n = 0
            h = tolower(h)
            for (i = 1; i <= length(h); i++) {
                c = substr(h, i, 1)
                v = index("0123456789abcdef", c) - 1
                if (v < 0) continue
                n = n * 16 + v
            }
            return n
        }
        {
            if (idx == 1) exit
            split($1, r, "-")
            path = (NF >= 6) ? $6 : "[anon]"
            if (index(path, pat) > 0 || index($1, pat) > 0) {
                s = h2d(r[1]); e = h2d(r[2])
                printf "%.0f %.0f %.0f %s %s\n", s, e, e - s, $2, path
                idx = 1
            }
        }' "/proc/$_pid/maps"
}

# 只取 4 个无空格字段：start end len perm
# 不能对 seg_info 的输出直接 set --：path 里的 [vdso] 会被 shell 当 glob 展开成
# 当前目录下某个单字符文件名（真机上就这么变成了 path=d）。
seg_nums() {
    seg_info "$1" "$2" | awk '{print $1, $2, $3, $4}'
}

# path 字段（可能含空格，单独取）
seg_path() {
    seg_info "$1" "$2" | awk '{
        for (i = 5; i <= NF; i++) printf "%s%s", (i > 5 ? " " : ""), $i
        printf "\n"
    }'
}

seg_pick() {
    seg_info "$@"
}

# ---------- 子命令 ----------
cmd_pid() {
    [ $# -ge 1 ] || die "用法: memtool.sh pid <名字>"
    _k=$1; _hit=0
    for d in /proc/[0-9]*; do
        [ -r "$d/cmdline" ] || continue
        _cn=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null)
        _cm=$(cat "$d/comm" 2>/dev/null)
        case "$_cm$_cn" in
          *"$_k"*)
            echo "${d#/proc/}	$_cm	$_cn"
            _hit=1 ;;
        esac
    done
    [ "$_hit" -eq 1 ] || { echo "没有匹配 '$_k' 的进程" >&2; return 1; }
}

cmd_maps() {
    _pid=${1:-}; [ -n "$_pid" ] || die "用法: memtool.sh maps <PID> [过滤]"
    [ -r "/proc/$_pid/maps" ] || die "打不开 /proc/$_pid/maps（PID 错或权限不足）"
    if [ $# -ge 2 ]; then
        grep -F -- "$2" "/proc/$_pid/maps"
    else
        cat "/proc/$_pid/maps"
    fi
}

cmd_seg() {
    _pid=${1:-}; _pat=${2:-}
    [ -n "$_pid" ] && [ -n "$_pat" ] || die "用法: memtool.sh seg <PID> <段名子串>"
    seg_pick "$_pid" "$_pat" || die "没有匹配 '$_pat' 的段"
}

cmd_segx() {
    _pid=${1:-}; _pat=${2:-}
    [ -n "$_pid" ] && [ -n "$_pat" ] || die "用法: memtool.sh segx <PID> <段名子串>"
    _n=$(seg_nums "$_pid" "$_pat")
    [ -n "$_n" ] || die "没有匹配 '$_pat' 的段"
    set -- $_n
    echo "start=0x$(d2h "$1") end=0x$(d2h "$2") len=$3 perm=$4 path=$(seg_path "$_pid" "$_pat")"
}

cmd_rd() {
    _pid=${1:-}; _addr=${2:-}; _len=${3:-}; shift 3 2>/dev/null || true
    [ -n "$_pid" ] && [ -n "$_addr" ] && [ -n "$_len" ] || \
        die "用法: memtool.sh rd <PID> <ADDR> <LEN> [-o FILE]"
    _out=
    while [ $# -gt 0 ]; do
        case "$1" in
          -o) _out=${2:-}; shift 2 ;;
          *) shift ;;
        esac
    done
    if [ -n "$_out" ]; then
        "$AMCTL" -d "$DEV" "$_pid" dump "$_addr" "$_len" -o "$_out" >/dev/null
    else
        "$AMCTL" -d "$DEV" "$_pid" dump "$_addr" "$_len"
    fi
}

cmd_wr() {
    _pid=${1:-}; _addr=${2:-}; _hex=${3:-}
    [ -n "$_pid" ] && [ -n "$_addr" ] && [ -n "$_hex" ] || \
        die "用法: memtool.sh wr <PID> <ADDR> <HEX>"
    "$AMCTL" -d "$DEV" "$_pid" write "$_addr" "$_hex"
}

cmd_dump() {
    _pid=${1:-}; _pat=${2:-}; shift 2 2>/dev/null || true
    _out=
    while [ $# -gt 0 ]; do
        case "$1" in
          -o) _out=${2:-}; shift 2 ;;
          *) shift ;;
        esac
    done
    [ -n "$_pid" ] && [ -n "$_pat" ] || die "用法: memtool.sh dump <PID> <段名子串> -o FILE"
    [ -n "$_out" ] || die "缺少 -o FILE"
    _n=$(seg_nums "$_pid" "$_pat")
    [ -n "$_n" ] || die "没有匹配 '$_pat' 的段"
    set -- $_n
    _s=$1; _len=$3; _perm=$4; _path=$(seg_path "$_pid" "$_pat")
    echo "段: start=0x$(d2h "$_s") len=$_len perm=$_perm $_path" >&2
    case "$_perm" in
      --x*) echo "警告：这是 execute-only 段，会 Bad address" >&2 ;;
    esac
    "$AMCTL" -d "$DEV" "$_pid" dump "$_s" "$_len" -o "$_out"
}

cmd_s() {
    _pid=${1:-}; _pat=${2:-}; _needle=${3:-}
    [ -n "$_pid" ] && [ -n "$_pat" ] && [ -n "$_needle" ] || \
        die "用法: memtool.sh s <PID> <段名子串> <字符串>"
    _n=$(seg_nums "$_pid" "$_pat")
    [ -n "$_n" ] || die "没有匹配 '$_pat' 的段"
    set -- $_n
    _s=$1; _len=$3
    _tmp=/data/local/tmp/.memtool.s.$$
    if ! "$AMCTL" -d "$DEV" "$_pid" dump "$_s" "$_len" -o "$_tmp" >/dev/null; then
        rm -f "$_tmp"
        echo "段读取失败（可能含 --xp 或未映射空洞）" >&2
        exit 1
    fi
    if grep -abo -- "$_needle" "$_tmp" 2>/dev/null; then
        :
    elif grep -ab -- "$_needle" "$_tmp" 2>/dev/null; then
        :
    else
        strings -t d "$_tmp" | grep -F -- "$_needle"
    fi > "$_tmp.hit"
    if [ -s "$_tmp.hit" ]; then
        # 文件偏移 + 段起始地址 -> 虚拟地址（awk 做 64 位加法）
        awk -v base="$_s" '
            {
                idx = index($0, ":")
                if (idx > 1) {
                    off = substr($0, 1, idx - 1)
                    if (off ~ /^[0-9]+$/)
                        printf "  文件偏移 %s  =>  虚拟地址 0x%x\n", off, base + off
                    else
                        printf "  %s\n", $0
                } else {
                    printf "  %s\n", $0
                }
            }' "$_tmp.hit"
    else
        echo "未命中（段内 $_len 字节）"
    fi
    rm -f "$_tmp" "$_tmp.hit"
}

cmd_st() {
    "$AMCTL" -d "$DEV" status
}

cmd_selfcheck() {
    _a=514914045952
    _b=514922369024
    _r=$((_a + 0))
    _p=$(printf '%d' "$_a")
    _e=$(expr "$_a" + 8323072 2>/dev/null)
    _w=$(echo "$_a 8323072" | awk '{printf "%.0f", $1 + $2}')
    echo "本机 shell 算术位宽自检"
    echo "  目标值         : $_a"
    echo "  \$(( _a ))     : $_r  $([ "$_r" = "$_a" ] && echo '[OK 64位]' || echo '[32位溢出，本脚本已绕开]')"
    echo "  printf '%d'    : $_p  $([ "$_p" = "$_a" ] && echo OK || echo FAIL)"
    echo "  expr _a+8323072: $_e  $([ "$_e" = "$_b" ] && echo OK || echo FAIL)"
    echo "  awk _a+8323072 : $_w  $([ "$_w" = "$_b" ] && echo OK || echo FAIL)"
    echo "  appmemctl      : $AMCTL"
    if "$AMCTL" -d "$DEV" status >/dev/null 2>&1; then
        echo "  模块状态       : 可用"
    else
        echo "  模块状态       : 不可用（$DEV 打不开或 ioctl 失败）"
    fi
    [ "$_p" = "$_a" ] && [ "$_e" = "$_b" ] && [ "$_w" = "$_b" ]
}

# ---------- 入口 ----------
[ $# -ge 1 ] || {
    sed -n '3,26p' "$0" 2>/dev/null | sed 's/^# \{0,1\}//'
    exit 2
}

_cmd=$1; shift
case "$_cmd" in
  pid)   cmd_pid "$@" ;;
  maps)  cmd_maps "$@" ;;
  seg)   cmd_seg "$@" ;;
  segx)  cmd_segx "$@" ;;
  rd)    cmd_rd "$@" ;;
  wr)    cmd_wr "$@" ;;
  dump)  cmd_dump "$@" ;;
  s|search) cmd_s "$@" ;;
  st|status) cmd_st ;;
  selfcheck) cmd_selfcheck ;;
  *) echo "未知子命令: $_cmd" >&2; exit 2 ;;
esac
