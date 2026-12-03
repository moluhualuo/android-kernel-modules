#!/usr/bin/env bash
# selftest-memtool.sh — 用一个假 appmemctl 在 WSL 里验证 memtool.sh 的
# 分块、hex->bin、偏移算术是否正确。不碰真机，只验证 shell 层逻辑。
#
# 假 appmemctl 语义与真的一致：read ADDR LEN -> 一行小写 hex；
# 数据源是 $FAKE_MEM 文件，ADDR 视为该文件内的绝对偏移。
set -u

SH_DIR=$(cd "$(dirname "$0")/../../out/peridot-6.1.138-android14-11-a16sdk36/sh" && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# ---- 1) 造 160 KiB 已知数据（跨过 64 KiB 块边界） ----
python3 - "$WORK/mem.bin" <<'PY'
import sys, hashlib
# 可预测的伪随机：每字节 = (i*37+11) & 0xff
n = 160 * 1024
data = bytes(((i * 37 + 11) & 0xFF) for i in range(n))
open(sys.argv[1], "wb").write(data)
print("mem.bin", n, hashlib.sha256(data).hexdigest())
PY

# ---- 2) 假 appmemctl ----
cat > "$WORK/appmemctl" <<'SH'
#!/usr/bin/env bash
set -u
[ "${1:-}" = "-d" ] && shift 2
# 真 appmemctl 里 status/hide/detach/selftest 是不带 PID 的子命令
case "${1:-}" in
  status) echo "abi_version=2 hidden=1 dev_detached=0 name_scrubbed=1"
          echo "list_offset=8 kobj_offset=80"; exit 0 ;;
esac
pid=$1; cmd=$2; addr=${3:-}; len=${4:-}
case "$cmd" in
  read)
    dd if="$FAKE_MEM" bs=1 skip="$addr" count="$len" status=none | od -An -v -tx1 | tr -d ' \n'
    echo ;;
  write)
    printf '%s' "$4" > "$FAKE_MEM.write.hex"; echo "wrote $(( ${#4} / 2 )) bytes" ;;
esac
SH
chmod +x "$WORK/appmemctl"

export FAKE_MEM="$WORK/mem.bin"
export AMCTL="$WORK/appmemctl"
MT="$SH_DIR/memtool.sh"
fail=0
chk() { if [ "$2" = "$3" ]; then echo "  OK    $1"; else echo "  FAIL  $1"; echo "        期望: $3"; echo "        实际: $2"; fail=1; fi; }

echo "== 1) 单块读（4096 B, 不触发分块） =="
got=$(sh "$MT" rd 1234 0 4096 | head -c 32)
exp=$(od -An -v -tx1 -N16 "$WORK/mem.bin" | tr -d ' \n')
chk "前 16 字节 hex" "$got" "$exp"

echo "== 2) 跨块读（160 KiB = 64K+64K+32K，rd 到文件） =="
sh "$MT" rd 1234 0 163840 -o "$WORK/out1.bin" >/dev/null 2>&1
a=$(sha256sum < "$WORK/mem.bin" | cut -d' ' -f1)
b=$(sha256sum < "$WORK/out1.bin" | cut -d' ' -f1)
chk "160 KiB 全量 sha256" "$b" "$a"
chk "文件大小" "$(stat -c %s "$WORK/out1.bin")" "163840"

echo "== 3) 非对齐起点 + 跨块（addr=100000, len=131072） =="
sh "$MT" rd 1234 100000 131072 -o "$WORK/out2.bin" >/dev/null 2>&1
exp2=$(tail -c +100001 "$WORK/mem.bin" | head -c 131072 | sha256sum | cut -d' ' -f1)
chk "非对齐跨块 sha256" "$(sha256sum < "$WORK/out2.bin" | cut -d' ' -f1)" "$exp2"

echo "== 4) 边界：正好 65536 / 65537 =="
sh "$MT" rd 1234 0 65536 -o "$WORK/out3.bin" >/dev/null 2>&1
chk "65536 字节" "$(stat -c %s "$WORK/out3.bin")" "65536"
sh "$MT" rd 1234 0 65537 -o "$WORK/out4.bin" >/dev/null 2>&1
chk "65537 字节（自动切两块）" "$(stat -c %s "$WORK/out4.bin")" "65537"
chk "65537 内容正确" "$(sha256sum < "$WORK/out4.bin" | cut -d' ' -f1)" \
    "$(head -c 65537 "$WORK/mem.bin" | sha256sum | cut -d' ' -f1)"

echo "== 5) 十六进制地址传参 =="
got=$(sh "$MT" rd 1234 0x1000 8)
exp=$(od -An -v -tx1 -j 4096 -N8 "$WORK/mem.bin" | tr -d ' \n')
chk "0x1000 起 8 字节" "$got" "$exp"

echo "== 6) status 透传 =="
got=$(sh "$MT" st 2>&1 | head -1)
chk "status 首行" "$got" "abi_version=2 hidden=1 dev_detached=0 name_scrubbed=1"

echo "== 7) 错误路径：没有 appmemctl =="
if AMCTL=/nonexistent/sub/dir/appmemctl sh "$MT" st >/dev/null 2>&1; then
    echo "  FAIL  应报错退出"; fail=1
else
    echo "  OK    无 appmemctl 时非零退出"
fi

echo
[ "$fail" -eq 0 ] && echo "===== memtool.sh 自检：全部通过 =====" || echo "===== 有失败项 ====="
exit "$fail"
