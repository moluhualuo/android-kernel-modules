#!/usr/bin/env python3
"""调试：列出 .ko 的段名与大小，确认 __versions 解析路径。"""
import struct
import sys

path = sys.argv[1]
d = open(path, "rb").read()
shoff = struct.unpack_from("<Q", d, 0x28)[0]
shentsize = struct.unpack_from("<H", d, 0x3A)[0]
shnum = struct.unpack_from("<H", d, 0x3C)[0]
shstrndx = struct.unpack_from("<H", d, 0x3E)[0]
print(f"shoff={shoff} shentsize={shentsize} shnum={shnum} shstrndx={shstrndx}")

raw = [struct.unpack_from("<IIQQQQ", d, shoff + i * shentsize) for i in range(shnum)]
str_off, str_size = raw[shstrndx][4], raw[shstrndx][5]
stab = d[str_off:str_off + str_size]


def secname(off):
    end = stab.find(b"\0", off)
    return stab[off:end].decode("latin1") if off < len(stab) else ""


for i, r in enumerate(raw):
    nm = secname(r[0])
    if nm in ("__versions", ".modinfo", ".gnu.linkonce.this_module") or "version" in nm:
        print(f"[{i}] {nm!r} type={r[1]} off=0x{r[4]:x} size={r[5]} (0x{r[5]:x})")

# 直接定位 __versions 并按 64 字节切
for i, r in enumerate(raw):
    if secname(r[0]) == "__versions":
        off, size = r[4], r[5]
        print(f"\n__versions raw: off=0x{off:x} size={size} entries={size//64}")
        for k in range(min(3, size // 64)):
            base = off + k * 64
            crc = struct.unpack_from("<I", d, base)[0]
            nm = d[base + 4:base + 60].split(b"\0")[0].decode("latin1")
            print(f"  [{k}] crc=0x{crc:08x} name={nm!r}")
        break
else:
    print("\n*** no __versions section found ***")
