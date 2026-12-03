#!/system/bin/sh
# manual-check.sh — 手工诊断：为什么读自己的 probe_target 会 Bad address
P=${1:?用法: manual-check.sh PID [ADDR]}
A=${2:-}

echo "=== 目标 $P ==="
grep -E "^(Name|State|TracerPid|Uid|Gid|CapEff|NoNewPrivs|Seccomp)" /proc/$P/status 2>/dev/null
echo

if [ -z "$A" ]; then
    echo "=== maps 前 10 行 ==="
    head -10 /proc/$P/maps
    echo
    echo "=== 本进程（appmemctl 的运行环境） ==="
    echo "uid=$(id -u) context 见下"
    cat /proc/self/attr/current 2>/dev/null
    echo
    echo "=== 目标 context ==="
    cat /proc/$P/attr/current 2>/dev/null
    exit 0
fi

AH=$(printf %x "$A")
echo "=== 目标地址 0x$AH ==="
grep -F "$AH" /proc/$P/maps || echo "  (maps 里没有这个地址)"
echo

echo "=== 对照 1：mstd 读 16 字节 ==="
/data/local/tmp/appmemctl "$P" read "$A" 16
echo "rc=$?"
echo

echo "=== 对照 2：/proc/PID/mem 读 16 字节（dd 用 iflag=skip_bytes 精确偏移） ==="
dd if=/proc/$P/mem bs=1 skip="$A" count=16 iflag=skip_bytes 2>&1 | od -An -tx1
echo "rc=$?"
echo

echo "=== 对照 3：目标 mm 的可访问性（mm_access 等价检查） ==="
echo "  dumpable: $(awk '/^CoreDumping/{print}' /proc/$P/status)"
echo "  /proc/$P/mem 能否 open:"
if exec 9</proc/$P/mem 2>/dev/null; then
    echo "    open OK"
    exec 9<&-
else
    echo "    open 失败 (errno 见 dmesg / SELinux)"
fi
echo

echo "=== 对照 4：换成读系统进程（已知能成功） ==="
SP=$(pidof surfaceflinger 2>/dev/null)
if [ -n "$SP" ]; then
    SA=$(grep -m1 ' r-xp ' /proc/$SP/maps | cut -d- -f1)
    if [ -n "$SA" ]; then
        echo "  surfaceflinger pid=$SP r-xp 段首 0x$SA"
        /data/local/tmp/appmemctl "$SP" read "0x$SA" 16
        echo "  rc=$?"
    fi
fi
