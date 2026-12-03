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
        e = st.find(b'\0', x)
        return st[x:e].decode()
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
    return out

# oracle: 315 个设备 vendor 模块
oracle = {}
nmod = 0
for p in glob.glob('/mnt/d/xianmu/nh/android-kernel/build/vmods/*.ko'):
    try:
        k = parse_ko(p)
        nmod += 1
        for name, crc in k['versions']:
            oracle.setdefault(name, set()).add(crc)
    except Exception as e:
        print('skip', p, e)
print('oracle modules=%d symbols=%d' % (nmod, len(oracle)))

for p in ['/root/build/appmem/mstd.ko', '/root/build/modhide/modhide.ko', '/root/build/hello/hello.ko']:
    if not os.path.exists(p):
        print('MISSING', p); continue
    k = parse_ko(p)
    mi = k['modinfo']
    print('\n=== %s ===' % p)
    print('  size=%d this_module=%d vermagic=%s' % (k['size'], k['this_module'], mi.get('vermagic')))
    print('  license=%s  __versions entries=%d' % (mi.get('license'), len(k['versions'])))
    diff = same = noref = 0
    bad = []
    for name, crc in k['versions']:
        if name not in oracle:
            noref += 1
        elif crc in oracle[name]:
            same += 1
        else:
            diff += 1; bad.append((name, crc, sorted(oracle[name])))
    ml = [c for n, c in k['versions'] if n == 'module_layout']
    print('  crc: diff=%d same=%d no-ref=%d' % (diff, same, noref))
    print('  module_layout crc=%s' % ('0x%08x' % ml[0] if ml else 'N/A'))
    for name, crc, exp in bad[:6]:
        print('    MISMATCH %-28s ours=0x%08x dev=%s' % (name, crc, ['0x%08x' % x for x in exp]))