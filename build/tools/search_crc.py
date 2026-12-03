import struct

PATH = '/mnt/d/xianmu/nh/android-kernel/build/_img/boot_kernel.bin'
img = open(PATH, 'rb').read()

TARGETS = {
    'module_layout=0xea759d7f': 0xea759d7f,
    'register_kprobe=0x0472cf3b': 0x0472cf3b,
    'unregister_kprobe=0xeb78b1ed': 0xeb78b1ed,
    'misc_register=0x9452cfee': 0x9452cfee,
    'tree_selfcalc_module_layout=0xa26bedb1': 0xa26bedb1,
}

for label, val in TARGETS.items():
    pat = struct.pack('<I', val)
    hits = []
    i = img.find(pat)
    while i >= 0 and len(hits) < 12:
        hits.append(i)
        i = img.find(pat, i + 1)
    print('%-42s pattern=%s hits=%d' % (label, pat.hex(), len(hits)))
    for h in hits:
        lo = max(0, h - 16)
        row = img[lo:h + 20]
        print('    0x%-8x ctx: %s' % (h, ' '.join('%02x' % c for c in row)))
    print()

# Show what a __kcrctab region looks like: dump 64 bytes around any module_layout hit
for label, val in TARGETS.items():
    if 'module_layout=0xea759d7f' != label:
        continue
    pat = struct.pack('<I', val)
    i = img.find(pat)
    if i >= 0:
        print('=== 128 bytes around first 0xea759d7f hit (0x%x) ===' % i)
        base = (i - 64) & ~3
        for o in range(base, base + 128, 16):
            row = img[o:o + 16]
            print('  0x%08x  %s' % (o, ' '.join('%02x' % c for c in row)))
        print('  as u32 array:', ['0x%08x' % struct.unpack_from('<I', img, o)[0] for o in range(base, base + 64, 4)])