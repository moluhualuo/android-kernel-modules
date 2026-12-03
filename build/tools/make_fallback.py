"""Blank the *name* of selected __versions entries in place.

check_version() (kernel/module/version.c) walks the module's __versions table and
compares names; a name that matches nothing makes it `continue` to the end, where
it does `pr_warn_once("no symbol version for %s")` and *returns 1* (allow).
So blanking an entry's name removes that symbol's CRC enforcement while leaving
the section size, entry count and every other CRC untouched — a byte-level
fallback for the handful of symbols the device oracle cannot confirm.

Usage: python3 make_fallback.py IN.ko OUT.ko symbol_name [symbol_name ...]
"""
import struct
import sys


def sections(b):
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    es, en, si = struct.unpack_from('<HHH', b, 0x3A)
    sh = b[e_shoff:e_shoff + es * en]
    _n, _t, _f, _a, so, ss, _l, _i, _al, _e = struct.unpack_from('<IIQQQQIIQQ', sh, si * es)
    st = b[so:so + ss]

    def nm(x):
        e = st.find(b'\0', x)
        return st[x:e].decode()

    out = {}
    for i in range(en):
        n, t, fl, a, o, sz, l, inf, al, ent = struct.unpack_from('<IIQQQQIIQQ', sh, i * es)
        out[nm(n)] = (o, sz, ent)
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    names = set(sys.argv[3:])
    b = bytearray(open(src, 'rb').read())
    sec = sections(b)
    if '__versions' not in sec:
        print('error: no __versions section in', src)
        return 1
    off, size, ent = sec['__versions']
    step = ent or 64
    hit = 0
    for j in range(size // step):
        base = off + j * step
        cur = bytes(b[base + 8:base + step]).split(b'\0')[0].decode('ascii', 'replace')
        if cur in names:
            b[base + 8] = 0
            print('blanked %-24s at file offset 0x%x' % (cur, base + 8))
            hit += 1
    if hit != len(names):
        print('warning: blanked %d of %d requested names (rest not present)' % (hit, len(names)))
    open(dst, 'wb').write(b)
    print('wrote %s (%d bytes)' % (dst, len(b)))
    return 0


if __name__ == '__main__':
    sys.exit(main())