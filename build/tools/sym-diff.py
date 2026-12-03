#!/usr/bin/env python3
"""Diff the symbol tables of two .ko files: function sizes + undefined sets."""
import struct
import sys


def syms(path):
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

    funcs = {}
    undef = set()
    for r in raw:
        if r[1] != 2:  # SHT_SYMTAB
            continue
        stroff = raw[struct.unpack_from("<I", d, r[4] + 0x28)[0]][4]
        n = r[5] // 24
        for i in range(n):
            o = r[4] + i * 24
            st_name, st_info, st_other, st_shndx = struct.unpack_from("<IBBH", d, o)
            st_value, st_size = struct.unpack_from("<QQ", d, o + 8)
            name = ""
            if st_name:
                e = d.find(b"\0", stroff + st_name)
                name = d[stroff + st_name:e].decode("latin1")
            if not name:
                continue
            typ = st_info & 0xF
            if st_shndx == 0:
                undef.add(name)
            elif typ == 2:  # STT_FUNC
                funcs[name] = st_size
    return funcs, undef


old_path, new_path = sys.argv[1], sys.argv[2]
fo, uo = syms(old_path)
fn, un = syms(new_path)

print("functions: old=%d new=%d" % (len(fo), len(fn)))
print()
print("%-40s %8s %8s %8s" % ("function", "old", "new", "delta"))
changed = 0
for k in sorted(set(fo) | set(fn)):
    a, b = fo.get(k), fn.get(k)
    if a != b:
        changed += 1
        print("%-40s %8s %8s %8s"
              % (k, a if a is not None else "-", b if b is not None else "-",
                 (b - a) if (a is not None and b is not None) else "?"))
if not changed:
    print("(identical)")
print()
print("undefined: only-old=%d only-new=%d"
      % (len(uo - un), len(un - uo)))
for s in sorted(uo - un):
    print("  - " + s)
for s in sorted(un - uo):
    print("  + " + s)
