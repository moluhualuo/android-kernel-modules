#!/usr/bin/env python3
"""交叉核对 out/ 里各 .ko 的 __versions 条目数（按 64 字节/条反推 + 解析符号名）"""
import os
import struct
import sys

REC = 64          # struct modversion_info: u64 crc + char name[56]
D = sys.argv[1] if len(sys.argv) > 1 else "."


def sections(d):
    shoff = struct.unpack_from("<Q", d, 0x28)[0]
    shentsize = struct.unpack_from("<H", d, 0x3A)[0]
    shnum = struct.unpack_from("<H", d, 0x3C)[0]
    shstrndx = struct.unpack_from("<H", d, 0x3E)[0]
    if not shoff or not shnum:
        return []
    raw = [struct.unpack_from("<IIQQQQ", d, shoff + i * shentsize) for i in range(shnum)]
    _, _, _, _, soff, ssize = raw[shstrndx]
    stab = d[soff:soff + ssize]

    def nm(o):
        e = stab.find(b"\0", o)
        return stab[o:e].decode("latin1") if o < len(stab) else ""

    return [(nm(r[0]), r[1], r[2], r[3], r[4], r[5]) for r in raw]


for fn in sorted(os.listdir(D)):
    if not fn.endswith(".ko"):
        continue
    d = open(os.path.join(D, fn), "rb").read()
    vers = tm = None
    for name, typ, flags, addr, off, size in sections(d):
        if name == "__versions":
            vers = (off, size)
        elif name == ".gnu.linkonce.this_module":
            tm = size
    recs = []
    if vers:
        off, size = vers
        n = size // REC
        for i in range(n):
            o = off + i * REC
            crc = struct.unpack_from("<Q", d, o)[0]
            nm = d[o + 8:o + 8 + 56].split(b"\0")[0].decode("latin1")
            recs.append((crc, nm))
        print(f"{fn}")
        print(f"  this_module = {tm}")
        print(f"  __versions  = {size} bytes -> {n} entries (reclen {REC})")
        print(f"  names       = {', '.join(r[1] for r in recs[:8])}"
              + (" ..." if n > 8 else ""))
    else:
        print(f"{fn}\n  __versions  = ABSENT")
