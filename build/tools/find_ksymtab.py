import struct

PATH = '/mnt/d/xianmu/nh/android-kernel/build/_img/boot_kernel.bin'
img = open(PATH, 'rb').read()
N = len(img)

Q = 0x1624f01          # "module_layout" inside __ksymtab_strings
LO = max(0, Q - 0x200000)

def i32(p):
    return struct.unpack_from('<i', img, p)[0]

# 1) find __ksymtab entry whose name_offset lands exactly on Q
hits = []
for p in range(LO, Q - 12, 4):
    n = i32(p + 4)
    if p + 4 + n == Q:
        hits.append(p)
print('name_offset hits:', ['0x%x' % h for h in hits])

def name_of(p):
    n = i32(p + 4)
    t = p + 4 + n
    if not (0 <= t < N):
        return None
    e = img.find(b'\0', t, t + 64)
    if e < 0:
        return None
    s = img[t:e]
    if not s or any(c < 32 or c > 126 for c in s):
        return None
    return s.decode()

STR_LO, STR_HI = Q - 0x8000, Q + 0x8000

for h in hits:
    print('\n== candidate entry 0x%x ==' % h)
    print('   name=%r value_off=%d ns_off=%d' % (name_of(h), i32(h), i32(h + 8)))
    # walk backwards: entries are 12 bytes apart
    p = h
    while True:
        q = p - 12
        if q < 0:
            break
        nm = name_of(q)
        if nm is None:
            break
        t = q + 4 + i32(q + 4)
        if not (STR_LO <= t <= STR_HI):
            break
        p = q
    start = p
    p = h
    while True:
        q = p + 12
        if q + 12 > N:
            break
        nm = name_of(q)
        if nm is None:
            break
        t = q + 4 + i32(q + 4)
        if not (STR_LO <= t <= STR_HI):
            break
        p = q
    end = p
    cnt = (end - start) // 12 + 1
    idx = (h - start) // 12
    print('   array 0x%x..0x%x  entries=%d  index_of_module_layout=%d' % (start, end, cnt, idx))
    print('   first=%r  near_end=%r' % (name_of(start), name_of(end)))
    # 2) __kcrctab follows __ksymtab (4-byte aligned)
    kc = (end + 12 + 3) & ~3
    for pad in range(0, 32, 4):
        v = struct.unpack_from('<I', img, kc + pad + idx * 4)[0]
        if v == 0xea759d7f:
            print('   *** __crc_module_layout = 0x%08x at 0x%x (kcrctab base 0x%x + pad %d)' % (v, kc + pad + idx * 4, kc + pad, pad))
            break
    else:
        print('   kcrctab probe at 0x%x+idx*4 -> 0x%08x (no match)' % (kc, struct.unpack_from('<I', img, kc + idx * 4)[0]))