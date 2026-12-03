import struct

IMG = '/mnt/d/xianmu/nh/android-kernel/build/_img/boot_kernel.bin'
img = open(IMG, 'rb').read()
Q = 0x1624f01

bases = [
    0xffffffc000000000, 0xffffffc080000000, 0xffffffc008000000,
    0xffff800010000000, 0xffff800008000000, 0xffffff8008000000,
    0xffffff8000000000, 0xffff000010000000,
]
for b in bases:
    v = (b + Q) & 0xffffffffffffffff
    pat = struct.pack('<Q', v)
    c = img.count(pat)
    print('base 0x%016x -> ptr 0x%016x  occurrences=%d' % (b, v, c))

# unsupervised: histogram of high 32 bits of 0xffff-prefixed qwords
try:
    import numpy as np
    a = np.frombuffer(img[:len(img) // 8 * 8], dtype=np.uint64)
    m = (a >> 48) == 0xffff
    sel = a[m]
    hi = (sel & 0xffffffff00000000).astype(np.uint64)
    uniq, cnts = np.unique(hi, return_counts=True)
    order = np.argsort(-cnts)[:10]
    print('\ntop high-32 prefixes of 0xffff.... qwords:')
    for i in order:
        print('  0x%016x  count=%d' % (int(uniq[i]), int(cnts[i])))
    print('total 0xffff qwords =', int(m.sum()))
except ImportError:
    print('numpy not available')