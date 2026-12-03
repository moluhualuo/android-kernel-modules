import struct
import sys

IMG = '/mnt/d/xianmu/nh/android-kernel/build/_img/boot_kernel.bin'
img = open(IMG, 'rb').read()


def versions(path):
    b = open(path, 'rb').read()
    off, = struct.unpack_from('<Q', b, 0x28)
    es, en, si = struct.unpack_from('<HHH', b, 0x3A)
    sh = b[off:off + es * en]
    _n, _t, _f, _a, so, ss, _l, _i, _al, _e = struct.unpack_from('<IIQQQQIIQQ', sh, si * es)
    st = b[so:so + ss]

    def nm(x):
        e = st.find(b'\0', x)
        return st[x:e].decode()

    for i in range(en):
        n, t, fl, a, o, sz, l, inf, al, ent = struct.unpack_from('<IIQQQQIIQQ', sh, i * es)
        if nm(n) != '__versions':
            continue
        step = ent or 64
        out = []
        for j in range(sz // step):
            crc = struct.unpack_from('<I', b, o + j * step)[0]
            name = bytes(b[o + j * step + 8:o + j * step + step]).split(b'\0')[0].decode('ascii', 'replace')
            out.append((name, crc))
        return out
    return []


def count(pat):
    n = 0
    i = img.find(pat)
    while i >= 0:
        n += 1
        i = img.find(pat, i + 1)
    return n


for ko in ['mstd.ko', 'modhide.ko']:
    path = '/mnt/d/xianmu/nh/android-kernel/build/dist/' + ko
    vs = versions(path)
    print('\n=== %s : %d entries, each CRC searched in the device Image ===' % (ko, len(vs)))
    miss = []
    zero = 0
    for name, crc in vs:
        c = count(struct.pack('<I', crc))
        flag = 'OK ' if c >= 1 else 'MISS'
        if c == 0:
            miss.append((name, crc))
        if crc == 0:
            zero += 1
        print('  %-4s %-30s 0x%08x  hits=%d' % (flag, name, crc, c))
    print('  --> missing: %d, zero-crc: %d' % (len(miss), zero))
    for name, crc in miss:
        print('      MISS %s 0x%08x' % (name, crc))