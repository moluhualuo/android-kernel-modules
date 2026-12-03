#!/usr/bin/env bash
# ko-strings-in-memory.sh — 列出 .ko 里"加载后会留在内核内存中"的可识别字符串
#
# 目的：scrub_on_hide 只清 struct module 的 name[56] 字段，
#       但 .modinfo / .rodata / .text 段里的字符串照样在 vmalloc 里躺着。
#       内核级反作弊扫内存找特征串时，这些就是指纹。
set -u
KO=${1:?用法: ko-strings-in-memory.sh <file.ko>}

echo "文件: $KO"
echo

echo "===== ALLOC 段（会被 load_module 复制进内核内存） ====="
python3 - "$KO" <<'PY'
import subprocess, sys, re
ko = sys.argv[1]
out = subprocess.run(["readelf", "-SW", ko], capture_output=True, text=True).stdout
for line in out.splitlines():
    m = re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+(\d+)", line)
    if not m:
        continue
    name, typ, addr, off, size, link, flags, align, entsize = m.groups()
    if "A" not in flags or typ in ("NOTE", "NULL"):
        continue
    print(f"  {name:<22} {typ:<10} size=0x{int(size,16):6x} ({int(size,16):>7,}) flags={flags}")
PY

echo
echo "===== .modinfo（加载后仍在内存，含 name/description/parm 说明） ====="
readelf -p .modinfo "$KO" 2>/dev/null | sed -n 's/^ *\[ *[0-9a-f]*\] *//p' | sed '/^$/d' | sed 's/^/  /'

echo
echo "===== ALLOC 段里的可识别特征串（内核内存可搜到） ====="
python3 - "$KO" <<'PY'
import subprocess, sys, re
ko = sys.argv[1]
out = subprocess.run(["readelf", "-SW", ko], capture_output=True, text=True).stdout
ranges = []
for line in out.splitlines():
    m = re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+(\d+)", line)
    if not m:
        continue
    name, typ, addr, off, size, link, flags, align, entsize = m.groups()
    if "A" not in flags or typ in ("NOTE", "NULL"):
        continue
    ranges.append((int(off, 16), int(size, 16), name))

data = open(ko, "rb").read()
pat = re.compile(rb"[\x20-\x7e]{6,}")
keys = ("mstd", "appmem", "/dev/", "memory access", "root/build",
        "hide", "scrub", "kallsyms", "access_remote_vm", "generic memory")
seen, hits = set(), []
for off, size, name in ranges:
    for m in pat.finditer(data[off:off + size]):
        s = m.group().decode("ascii")
        if not any(k in s.lower() for k in keys):
            continue
        if s in seen:
            continue
        seen.add(s)
        hits.append((name, off + m.start(), s))
for name, off, s in hits[:50]:
    print(f"  {name:<18} 0x{off:06x}  {s}")
print(f"\n  合计 {len(hits)} 条")
PY
