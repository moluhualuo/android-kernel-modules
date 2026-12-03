#!/usr/bin/env bash
# scan-xom.sh — 扫游戏（或任意）进程里的 execute-only 段，并做两条读取路径的对照
#
# 用法：
#   ./scan-xom.sh                 # 列出候选进程
#   ./scan-xom.sh com.miHoYo      # 按进程名匹配
#   ./scan-xom.sh 12345           # 按 PID
#   ADB=/mnt/e/platform-tools/adb.exe ./scan-xom.sh com.miHoYo
#
# 输出三段：
#   1) 该进程 maps 的 perm 分布
#   2) 所有 --xp 段，按来源文件归类（游戏自带 .so / 系统库 / JIT / 匿名）
#   3) 取第一个 --xp 段，分别用 /proc/PID/mem（带 FOLL_FORCE）和 mstd（不带）读同一地址
set -u

ADB=${ADB:-adb}
TARGET=${1:-}
HERE=$(cd "$(dirname "$0")" && pwd)
APPMEMCTL=${APPMEMCTL:-/data/local/tmp/appmem6*/appmemctl}

cat > "$HERE/.xom.sh" <<'DEV'
#!/system/bin/sh
# 设备侧：$1 = PID 或 进程名关键词
T="$1"
if [ -z "$T" ]; then
    echo "=== 候选进程（前 25） ==="
    ps -A -o PID,PPID,RSS,NAME 2>/dev/null | head -25
    exit 0
fi

case "$T" in
  *[!0-9]*) PIDS=$(ps -A -o PID,NAME 2>/dev/null | grep -F "$T" | grep -v grep | awk '{print $1}') ;;
  *)        PIDS=$T ;;
esac
[ -z "$PIDS" ] && { echo "没有匹配 '$T' 的进程"; exit 1; }

for pid in $PIDS; do
    M=/proc/$pid/maps
    [ -r "$M" ] || continue
    name=$(cat /proc/$pid/comm 2>/dev/null)
    echo "=============================================================="
    echo "PID=$pid  comm=$name"
    echo "=============================================================="

    echo "--- 1) perm 分布 ---"
    awk '{print $2}' "$M" | sort | uniq -c | sort -rn

    echo
    echo "--- 2) execute-only 段（--xp） ---"
    XOM=$(grep -c ' --xp ' "$M")
    echo "count = $XOM"
    if [ "$XOM" -gt 0 ]; then
        grep ' --xp ' "$M" | awk '{
            path = (NF >= 6) ? $6 : "[anon]";
            n = split(path, a, "/");
            base = a[n];
            if (path ~ /^\[/) base = path;
            printf "%-18s %-12s %s\n", $1, $5, base
        }' | sort -k3 | head -40
        echo
        echo "按来源归类："
        grep ' --xp ' "$M" | awk '{
            path = (NF >= 6) ? $6 : "[anon]";
            if (path ~ /^\/data\/app\//)        k = "游戏/应用自带 .so (data/app)";
            else if (path ~ /^\/system\//)      k = "系统库 (system)";
            else if (path ~ /^\/apex\//)        k = "APEX 库 (apex)";
            else if (path ~ /^\/vendor\//)      k = "vendor 库";
            else if (path ~ /jit|dalvik|code_cache/) k = "ART JIT / code cache";
            else if (path ~ /^\[/)              k = "匿名段 " path;
            else                                k = "其他 " path;
            c[k]++
        } END { for (k in c) printf "  %-38s %d\n", k, c[k] }' | sort -k2 -rn
    fi

    echo
    echo "--- 3) 普通可读段对照（r-x / r-- / rw-） ---"
    for p in 'r-xp' 'r--p' 'rw-p'; do
        echo -n "  $p : "
        grep -c " $p " "$M"
    done

    # 4) 读取对照：第一个 --xp 段
    if [ "$XOM" -gt 0 ]; then
        ADDR=$(grep ' --xp ' "$M" | head -1 | cut -d- -f1)
        PATH1=$(grep ' --xp ' "$M" | head -1 | awk '{print (NF>=6)?$6:"[anon]"}')
        echo
        echo "--- 4) 读取对照 @ 0x$ADDR  ($PATH1) ---"
        echo -n "  /proc/$pid/mem (FOLL_FORCE) : "
        dd if=/proc/$pid/mem bs=1 skip=$((0x$ADDR)) count=16 2>/dev/null \
            | od -An -tx1 | tr -d '\n' | sed 's/^/ /'
        echo
        CTL=$(ls /data/local/tmp/appmem6*/appmemctl 2>/dev/null | head -1)
        if [ -n "$CTL" ]; then
            echo -n "  mstd  (无 FOLL_FORCE)      : "
            "$CTL" $pid read "0x$ADDR" 16 2>&1 | head -1
        else
            echo "  mstd  (无 FOLL_FORCE)      : appmemctl 未找到"
        fi
    fi
    echo
done
DEV

if [ -z "$TARGET" ]; then
    "$ADB" push "$HERE/.xom.sh" /data/local/tmp/xom.sh >/dev/null 2>&1 || {
        echo "push 失败：设备连了吗？"; exit 2; }
    "$ADB" shell "su -c 'sh /data/local/tmp/xom.sh'"
else
    "$ADB" push "$HERE/.xom.sh" /data/local/tmp/xom.sh >/dev/null 2>&1 || {
        echo "push 失败：设备连了吗？"; exit 2; }
    "$ADB" shell "su -c 'sh /data/local/tmp/xom.sh \"$TARGET\"'"
fi
