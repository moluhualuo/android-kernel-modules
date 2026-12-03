#!/usr/bin/env python3
"""Dump and diff .modinfo key=value strings of two .ko files."""
import struct
import sys


def modinfo(path):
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

    for r in raw:
        if nm(r[0]) == ".modinfo":
            blk = d[r[4]:r[4] + r[5]]
            return [s.decode("latin1") for s in blk.split(b"\0") if s]
    return []


old_path, new_path = sys.argv[1], sys.argv[2]
a = modinfo(old_path)
b = modinfo(new_path)
print("OLD entries (%d):" % len(a))
for s in a:
    print("  " + s)
print()
print("NEW entries (%d):" % len(b))
for s in b:
    print("  " + s)
print()
only_old = [x for x in a if x not in b]
only_new = [x for x in b if x not in a]
print("only in OLD: %d" % len(only_old))
for s in only_old:
    print("  - " + s)
print("only in NEW: %d" % len(only_new))
for s in only_new:
    print("  + " + s)
