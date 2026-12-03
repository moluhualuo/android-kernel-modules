import struct
from collections import Counter

IMG = '/mnt/d/xianmu/nh/android-kernel/build/_img/boot_kernel.bin'
img = open(IMG, 'rb').read()
Q = 0x1624f01

cnt = Counter()
found = []
for p in range(0, len(img) - 8, 8):
    v = struct.unpack_from('<Q', img, p)[0]
    if (v >> 48) != 0xffff:
        continue
    t = v - Q
    if (t >> 48) == 0xffff:
        cnt[t] += 1
        found.append((p, v, t))

print('candidate _text_va values (v - 0x1624f01):')
for base, c in cnt.most_common(8):
    print('  0x%016x  count=%d' % (base, c))
print('total candidates =', len(found))
for p, v, t in found[:8]:
    print('  at 0x%x: ptr=0x%016x -> base=0x%016x' % (p, v, t))