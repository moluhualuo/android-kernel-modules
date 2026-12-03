#!/usr/bin/env python3
"""describe-ko.py — 从 .ko 二进制直接还原「这个模块能干什么」

输出：modinfo / 节大小 / undefined 符号（内核 API 面）/ 字符串里的节点名与 ioctl 语义
"""
import struct
import sys

REC = 64


def sections(d):
    shoff = struct.unpack_from("<Q", d, 0x28)[0]
    shentsize = struct.unpack_from("<H", d, 0x3A)[0]
    shnum = struct.unpack_from("<H", d, 0x3C)[0]
    shstrndx = struct.unpack_from("<H", d, 0x3E)[0]
    raw = [struct.unpack_from("<IIQQQQ", d, shoff + i * shentsize) for i in range(shnum)]
    _, _, _, _, soff, ssize = raw[shstrndx]
    stab = d[soff:soff + ssize]

    def nm(o):
        e = stab.find(b"\0", o)
        return stab[o:e].decode("latin1") if o < len(stab) else ""

    return [(nm(r[0]), r[1], r[2], r[3], r[4], r[5]) for r in raw]


def symtab(d, secs):
    idx = {i: s[0] for i, s in enumerate(secs)}
    out = []
    for name, typ, flags, addr, off, size in secs:
        if typ != 2:  # SHT_SYMTAB
            continue
        strtab_off = secs[struct.unpack_from("<I", d, off + 0x28)[0]][4]
        n = size // 24
        for i in range(n):
            o = off + i * 24
            st_name, st_info, st_other, st_shndx = struct.unpack_from("<IBBH", d, o)
            e = d.find(b"\0", strtab_off + st_name)
            nm = d[strtab_off + st_name:e].decode("latin1")
            if not nm:
                continue
            out.append({
                "name": nm,
                "bind": st_info >> 4,
                "type": st_info & 0xF,
                "shndx": st_shndx,
                "sec": idx.get(st_shndx, "UND" if st_shndx == 0 else str(st_shndx)),
            })
    return out


p = sys.argv[1]
d = open(p, "rb").read()
secs = sections(d)

print(f"file        : {p}")
print(f"size        : {len(d):,}")
print()
print("=== .modinfo ===")
for name, typ, flags, addr, off, size in secs:
    if name == ".modinfo":
        for item in d[off:off + size].split(b"\0"):
            if b"=" in item:
                k, v = item.decode("utf-8", "replace").split("=", 1)
                print(f"  {k:14s} = {v}")

print()
print("=== 关键节 ===")
for name, typ, flags, addr, off, size in secs:
    if name in (".gnu.linkonce.this_module", "__versions", ".text", ".data",
                ".rodata", ".init.text", ".exit.text", ".data.once"):
        print(f"  {name:32s} size={size:,}")

print()
syms = symtab(d, secs)
und = sorted({s["name"] for s in syms if s["shndx"] == 0})
print(f"=== undefined 内核符号（{len(und)} 个，即它调用的内核 API 面） ===")
for n in und:
    print(f"  {n}")

print()
print("=== 模块自身导出的符号 ===")
exp = sorted({s["name"] for s in syms if s["shndx"] != 0 and s["bind"] == 1
              and s["type"] in (1, 2)})
for n in exp:
    print(f"  {n}")

print()
print("=== 字符串线索（设备节点 / ioctl / 参数） ===")
import re
for m in sorted(set(re.findall(rb"[\x20-\x7e]{5,}", d))):
    s = m.decode("latin1")
    if any(k in s for k in ("/dev/", "appmem", "mstd", "ioctl", "hide", "scrub",
                            "PAGE", "pid", "len", "addr", "magic", "misc")):
        print(f"  {s}")
