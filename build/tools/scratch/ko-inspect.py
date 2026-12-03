#!/usr/bin/env python3
"""Minimal ELF64 inspector: vermagic + __versions CRCs + undefined symbols.
No readelf needed (runs on Windows)."""
import struct, sys, os

def parse(path):
    b = open(path, 'rb').read()
    if b[:4] != b'\x7fELF':
        return None
    cls, data = b[4], b[5]
    if cls != 2 or data != 1:
        return None
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3A)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, off)
        secs.append(dict(name_off=name, type=typ, offset=offset, size=size, link=link, entsize=entsize))
    shstr = secs[e_shstrndx]
    strtab = b[shstr['offset']:shstr['offset'] + shstr['size']]
    for s in secs:
        end = strtab.find(b'\0', s['name_off'])
        s['name'] = strtab[s['name_off']:end].decode('ascii', 'replace')
    return b, secs

def versions(b, secs):
    s = next((x for x in secs if x['name'] == '__versions'), None)
    if not s:
        return []
    raw = b[s['offset']:s['offset'] + s['size']]
    out = []
    for off in range(0, len(raw) - 64 + 1, 64):
        crc, = struct.unpack_from('<Q', raw, off)
        nm = raw[off + 8:off + 64].split(b'\0')[0].decode('ascii', 'replace')
        if nm:
            out.append((nm, crc))
    return out

def modinfo(b, secs):
    s = next((x for x in secs if x['name'] == '.modinfo'), None)
    if not s:
        return {}
    raw = b[s['offset']:s['offset'] + s['size']]
    d = {}
    for item in raw.split(b'\0'):
        if b'=' in item:
            k, v = item.split(b'=', 1)
            d[k.decode()] = v.decode('ascii', 'replace')
    return d

def undef(b, secs):
    """undefined symbol names via .symtab"""
    syms = next((x for x in secs if x['name'] == '.symtab'), None)
    strt = syms and secs[syms['link']]
    if not syms or not strt:
        return []
    stab = b[strt['offset']:strt['offset'] + strt['size']]
    out = []
    for off in range(0, syms['size'], 24):
        nameoff, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', b, syms['offset'] + off)
        if shndx == 0 and nameoff:
            end = stab.find(b'\0', nameoff)
            out.append(stab[nameoff:end].decode('ascii', 'replace'))
    return out

for p in sys.argv[1:]:
    r = parse(p)
    print("===== %s (%d bytes)" % (p, os.path.getsize(p)))
    if not r:
        print("  not ELF64LE"); continue
    b, secs = r
    mi = modinfo(b, secs)
    print("  name=%s vermagic=%r" % (mi.get('name'), mi.get('vermagic')))
    print("  depends=%r srcversion=%r retpoline=%r" % (mi.get('depends'), mi.get('srcversion'), mi.get('retpoline')))
    v = versions(b, secs)
    print("  __versions entries=%d" % len(v))
    for n, c in v:
        if n in ('module_layout',) or n.startswith('__') or 'trace' in n:
            print("    %-32s 0x%08x" % (n, c))
    u = undef(b, secs)
    interesting = [x for x in u if x in ('module_layout', 'kallsyms_lookup_name')]
    print("  undefined total=%d special=%r" % (len(u), interesting))