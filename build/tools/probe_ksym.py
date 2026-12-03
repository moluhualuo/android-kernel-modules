import struct

PATH = '/mnt/d/xianmu/nh/android-kernel/build/_img/boot_kernel.bin'
img = open(PATH, 'rb').read()
N = len(img)
Q = 0x1624f01

def hexdump(lo, ln, base=None):
    base = lo if base is None else base
    for o in range(lo, lo + ln, 16):
        row = img[o:o + 16]
        h = ' '.join('%02x' % c for c in row)
        a = ''.join(chr(c) if 32 <= c < 127 else '.' for c in row)
        print('%08x  %-47s  %s' % (o, h, a))

print('=== 256 bytes before __ksymtab_strings start ===')
hexdump(Q - 256, 256, Q - 256)

# walk back to find the first printable of the strings blob
s = Q
while s > 0 and (32 <= img[s - 1] < 127 or img[s - 1] == 0):
    s -= 1
print('\nstrings blob plausible start = 0x%x' % s)

# look for 24-byte {value, name, ns} entries where both pointers are 0xffff....
print('\n=== candidate 24-byte entries in the 4KB before the blob ===')
for p in range(max(0, s - 4096 - 24), s - 24):
    v, n, ns = struct.unpack_from('<QQQ', img, p)
    if (v >> 48) == 0xffff and (n >> 48) == 0xffff:
        t = (n & 0xffffffff)
        # try to resolve: string at file offset t - base for a base we solve below
        print('  p=0x%x v=0x%016x n=0x%016x ns=0x%016x' % (p, v, n, ns))

print('\n=== 16-byte {value,name} probe (in case ns is absent) ===')
for p in range(max(0, s - 1024 - 16), s - 16):
    v, n = struct.unpack_from('<QQ', img, p)
    if (v >> 48) == 0xffff and (n >> 48) == 0xffff:
        print('  p=0x%x v=0x%016x n=0x%016x' % (p, v, n))