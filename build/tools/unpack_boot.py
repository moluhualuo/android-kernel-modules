import struct
import os
import sys

P = '/mnt/c/Users/Administrator/.dsh/attachments/v1/files/df/dfb05e468abe1d58220a6c6037c5015b70a4f2a35d88e9ff981b771ad82211ee/LUN4_boot_a.img'
OUT = '/mnt/d/xianmu/nh/android-kernel/build/_img'

b = open(P, 'rb').read()
print('file size = %d (0x%x)' % (len(b), len(b)))
print('magic      =', b[0:8])

kernel_size, = struct.unpack_from('<I', b, 8)
ramdisk_size, = struct.unpack_from('<I', b, 12)
os_version, = struct.unpack_from('<I', b, 16)
header_size, = struct.unpack_from('<I', b, 20)
reserved = struct.unpack_from('<4I', b, 24)
header_version, = struct.unpack_from('<I', b, 40)
cmdline = b[44:44 + 512].split(b'\0')[0]
print('kernel_size   = %d (0x%x)' % (kernel_size, kernel_size))
print('ramdisk_size  = %d (0x%x)' % (ramdisk_size, ramdisk_size))
print('os_version    = 0x%08x' % os_version)
print('header_size   = %d' % header_size)
print('reserved      =', ['0x%08x' % x for x in reserved])
print('header_version= %d' % header_version)
print('cmdline       =', cmdline.decode('ascii', 'replace'))

# v4: signature_size at 24+16=... follow reserved layout: 4 reserved words
sig_size, = struct.unpack_from('<I', b, 24 + 16)
print('signature_size= %d (0x%x)' % (sig_size, sig_size))

kstart = 4096
kernel = b[kstart:kstart + kernel_size]
rdstart = kstart + kernel_size
ramdisk = b[rdstart:rdstart + ramdisk_size]
print('kernel @ 0x%x  first16=%s' % (kstart, kernel[:16].hex()))
print('ramdisk @ 0x%x first16=%s' % (rdstart, ramdisk[:16].hex()))
print('bytes after kernel+ramdisk = %d' % (len(b) - rdstart - ramdisk_size))

for name, data in (('boot_kernel.bin', kernel), ('boot_ramdisk.bin', ramdisk)):
    p = os.path.join(OUT, name)
    open(p, 'wb').write(data)
    print('wrote %s (%d bytes)' % (p, len(data)))

# kernel magic sniff
m = kernel[:4]
tag = 'unknown'
if m == b'\x1f\x8b\x08\x00' or m[:3] == b'\x1f\x8b\x08':
    tag = 'gzip'
elif m == b'\x02\x21\x4c\x18':
    tag = 'lz4-legacy'
elif m == b'\x04\x22\x4d\x18':
    tag = 'lz4-frame'
elif m[:4] == b'\x89LZO' or m[:2] == b'\x89\x4c':
    tag = 'lzo'
elif m[:2] == b'\x5d\x00':
    tag = 'lzma'
elif m[:4] == b'\x7fELF':
    tag = 'ELF'
elif m[0x38:0x3c] == b'ARM\x64' or m[0x38:0x3b] == b'ARM':
    tag = 'arm64-Image'
print('kernel magic tag = %s' % tag)
print('kernel @0x38 =', kernel[0x38:0x40].hex(), 'text_offset?', kernel[0x08:0x10].hex())