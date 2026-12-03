#!/usr/bin/env python3
"""Compare ELF section sizes between two .ko files.

Usage: sec-diff.py old.ko new.ko
"""
import struct
import sys


def sections(path):
    d = open(path, "rb").read()
    shoff = struct.unpack_from("<Q", d, 0x28)[0]
    shentsize = struct.unpack_from("<H", d, 0x3A)[0]
    shnum = struct.unpack_from("<H", d, 0x3C)[0]
    shstrndx = struct.unpack_from("<H", d, 0x3E)[0]
    raw = [struct.unpack_from("<IIQQQQ", d, shoff + i * shentsize)
           for i in range(shnum)]
    s_off, s_size = raw[shstrndx][4], raw[shstrndx][5]
    stab = d[s_off:s_off + s_size]

    def nm(o):
        if o >= len(stab):
            return ""
        e = stab.find(b"\0", o)
        return stab[o:e].decode("latin1")

    return {nm(r[0]): r[5] for r in raw if nm(r[0])}, len(d)


old_path, new_path = sys.argv[1], sys.argv[2]
o, osz = sections(old_path)
n, nsz = sections(new_path)

print("old size: %d" % osz)
print("new size: %d  (delta %+d)" % (nsz, nsz - osz))
print()
print("%-32s %10s %10s %10s" % ("section", "old", "new", "delta"))
for k in sorted(set(o) | set(n)):
    if k.startswith(".debug") or k.startswith(".rela"):
        continue
    a, b = o.get(k, 0), n.get(k, 0)
    if a != b:
        print("%-32s %10d %10d %+10d" % (k, a, b, b - a))
print()
print("(debug/rela sections hidden)")

# 汇总让 debug 差异可见
dbg_old = sum(v for k, v in o.items() if k.startswith(".debug"))
dbg_new = sum(v for k, v in n.items() if k.startswith(".debug"))
rel_old = sum(v for k, v in o.items() if k.startswith(".rela"))
rel_new = sum(v for k, v in n.items() if k.startswith(".rela"))
print("total .debug  old=%d new=%d (%+d)" % (dbg_old, dbg_new, dbg_new - dbg_old))
print("total .rela   old=%d new=%d (%+d)" % (rel_old, rel_new, rel_new - rel_old))
