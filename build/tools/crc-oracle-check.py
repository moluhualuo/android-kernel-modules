#!/usr/bin/env python3
"""Build a CRC oracle from vendor .ko files and diff a target .ko against it.

Layout note: struct modversion_info is { unsigned long crc; char name[56]; },
so on 64-bit each 64-byte record is crc at +0 (only low 32 bits are real)
and the name at +8.

Usage: crc-oracle-check.py <target.ko> <vmods_dir>
Exit: 0 = every symbol matches, 1 = at least one differing CRC, 2 = usage.
"""
import glob
import os
import struct
import sys

REC = 64
NAME_OFF = 8


def elf_sections(data):
    """Return [(name, type, flags, addr, offset, size), ...]."""
    if data[:4] != b"\x7fELF" or data[4] != 2:
        return []
    e_shoff = struct.unpack_from("<Q", data, 0x28)[0]
    e_shentsize = struct.unpack_from("<H", data, 0x3A)[0]
    e_shnum = struct.unpack_from("<H", data, 0x3C)[0]
    e_shstrndx = struct.unpack_from("<H", data, 0x3E)[0]
    if not e_shoff or not e_shnum or e_shstrndx >= e_shnum:
        return []
    raw = [struct.unpack_from("<IIQQQQ", data, e_shoff + i * e_shentsize)
           for i in range(e_shnum)]
    str_off, str_size = raw[e_shstrndx][4], raw[e_shstrndx][5]
    stab = data[str_off:str_off + str_size]

    def secname(off):
        if off >= len(stab):
            return ""
        end = stab.find(b"\0", off)
        return stab[off:end].decode("latin1")

    return [(secname(r[0]), r[1], r[2], r[3], r[4], r[5]) for r in raw]


def versions(data):
    """Return {symbol: crc} from the __versions section."""
    for name, typ, flags, addr, off, size in elf_sections(data):
        if name != "__versions":
            continue
        res = {}
        for i in range(size // REC):
            base = off + i * REC
            crc = struct.unpack_from("<Q", data, base)[0] & 0xFFFFFFFF
            sym = data[base + NAME_OFF:base + REC].split(b"\0")[0].decode("latin1")
            if sym:
                res[sym] = crc
        return res
    return {}


def build_oracle(vmods_dir):
    oracle = {}
    conflicts = {}
    files = sorted(glob.glob(os.path.join(vmods_dir, "*.ko")))
    for f in files:
        try:
            with open(f, "rb") as fh:
                data = fh.read()
        except OSError:
            continue
        for sym, crc in versions(data).items():
            if sym in oracle:
                if oracle[sym] != crc:
                    conflicts.setdefault(sym, {oracle[sym]}).add(crc)
            else:
                oracle[sym] = crc
    return oracle, conflicts, len(files)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    target, vmods = sys.argv[1], sys.argv[2]
    with open(target, "rb") as f:
        mine = versions(f.read())
    oracle, conflicts, nfiles = build_oracle(vmods)
    print(f"oracle : {nfiles} vendor modules, {len(oracle)} distinct symbols")
    print(f"target : {os.path.basename(target)}, {len(mine)} __versions entries")
    if conflicts:
        print(f"note   : {len(conflicts)} symbols already disagree across vendor modules")
    print()

    ok, diff, missing = [], [], []
    for sym, crc in sorted(mine.items()):
        if sym not in oracle:
            missing.append((sym, crc))
        elif oracle[sym] == crc:
            ok.append(sym)
        else:
            diff.append((sym, crc, oracle[sym]))

    print(f"CRC match     : {len(ok)}")
    print(f"CRC DIFF      : {len(diff)}")
    for sym, a, b in diff:
        print(f"   {sym:34s} mine=0x{a:08x}  device=0x{b:08x}")
    print(f"oracle missing: {len(missing)}")
    for sym, a in missing:
        print(f"   {sym:34s} mine=0x{a:08x}  (no vendor module references it)")
    return 0 if not diff else 1


if __name__ == "__main__":
    sys.exit(main())
