import struct, glob, os, sys

def parse_ko(path):
    b = open(path, 'rb').read()
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    es, en, si = struct.unpack_from('<HHH', b, 0x3A)
    h = b[e_shoff:e_shoff + es * en]
    secs = []
    for i in range(en):
        n, t, fl, a, o, sz, l, inf, al, ent = struct.unpack_from('<IIQQQQIIQQ', h, i * es)
        secs.append((n, t, o, sz, ent))
    _n, _t, _f, _a, so, ss, _l, _i, _al, _e = struct.unpack_from('<IIQQQQIIQQ', h, si * es)
    st = b[so:so + ss]
    def nm(x):
        e = st.find(b'\0', x); return st[x:e].decode()
    d = {nm(n): (o, sz, ent) for n, t, o, sz, ent in secs}
    out = {'path': path, 'size': len(b), 'secs': d}
    o, sz, _ = d.get('.modinfo', (0, 0, 0))
    info = {}
    for it in b[o:o + sz].split(b'\0'):
        if b'=' in it:
            k, v = it.split(b'=', 1)
            info[k.decode()] = v.decode('ascii', 'replace')
    out['modinfo'] = info
    out['this_module'] = d.get('.gnu.linkonce.this_module', (0, -1, 0))[1]
    vers = []
    o, sz, ent = d.get('__versions', (0, 0, 0))
    step = ent or 64
    for i in range(sz // step):
        crc = struct.unpack_from('<Q', b, o + i * step)[0] & 0xffffffff
        name = b[o + i * step + 8:o + i * step + step].split(b'\0')[0].decode('ascii', 'replace')
        vers.append((name, crc))
    out['versions'] = vers
    o, sz, ent = d.get('__ksymtab_strings', (0, 0, 0))
    out['ksymtab_strings'] = b[o:o + sz] if sz else b''
    return out

D = '/mnt/d/xianmu/nh/android-kernel/build'
oracle = {}
nmod = 0
for p in glob.glob(D + '/vmods/*.ko'):
    try:
        k = parse_ko(p); nmod += 1
        for name, crc in k['versions']:
            oracle.setdefault(name, set()).add(crc)
    except Exception:
        pass
print('oracle: %d modules, %d symbols' % (nmod, len(oracle)))

dev_ko = parse_ko(D + '/_img/extracted/kernelsu.ko')
print('device kernelsu.ko: this_module=%d vermagic=%s entries=%d'
      % (dev_ko['this_module'], dev_ko['modinfo'].get('vermagic'), len(dev_ko['versions'])))

for name in ['mstd.ko', 'modhide.ko', 'hello.ko', 'hello_misc.ko', 'mstd-univ.ko', 'modhide-univ.ko']:
    p = D + '/dist/' + name
    if not os.path.exists(p):
        print('MISSING', name); continue
    k = parse_ko(p)
    mi = k['modinfo']
    diff = same = noref = 0
    bad = []
    for n, crc in k['versions']:
        if n not in oracle:
            noref += 1
        elif crc in oracle[n]:
            same += 1
        else:
            diff += 1; bad.append((n, crc))
    ml = [c for n, c in k['versions'] if n == 'module_layout']
    print('\n%-18s size=%-7d this_module=%-5d entries=%-3d %s'
          % (name, k['size'], k['this_module'], len(k['versions']), mi.get('vermagic')))
    print('  license=%s  module_layout=%s  crc(diff/same/noref)=%d/%d/%d'
          % (mi.get('license'), ('0x%08x' % ml[0]) if ml else 'N/A', diff, same, noref))
    for n, crc in bad[:5]:
        print('    MISMATCH', n, '0x%08x' % crc)