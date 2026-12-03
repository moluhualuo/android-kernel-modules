#!/system/bin/sh
# try-sizes.sh — 试不同长度，定位 65536 是否失败
P=${1:?PID}
A=${2:?ADDR 十进制}

for n in 16 4096 32768 65536; do
    printf "len=%-6s " "$n"
    out=$(/data/local/tmp/appmemctl "$P" read "$A" "$n" 2>&1)
    rc=$?
    if [ $rc -eq 0 ]; then
        echo "rc=0 hexlen=${#out}"
    else
        echo "rc=$rc out=$out"
    fi
done

echo
echo "--- 用 mktemp 而不是命令替换（避免 shell 变量捕获大输出） ---"
F=/data/local/tmp/.try.$$
/data/local/tmp/appmemctl "$P" read "$A" 65536 > "$F" 2>&1
echo "rc=$? filebytes=$(wc -c < "$F")"
head -c 40 "$F"; echo
rm -f "$F"

echo
echo "--- 最后一块（段末 64KB） ---"
LAST=$((A + 8388608 - 65536))
printf "addr=%s " "$LAST"
/data/local/tmp/appmemctl "$P" read "$LAST" 65536 > /dev/null 2>&1
echo "rc=$?"

echo
echo "--- 循环读两次，看是否第二次失败 ---"
/data/local/tmp/appmemctl "$P" read "$A" 65536 > /dev/null 2>&1; echo "1st rc=$?"
/data/local/tmp/appmemctl "$P" read "$A" 65536 > /dev/null 2>&1; echo "2nd rc=$?"
