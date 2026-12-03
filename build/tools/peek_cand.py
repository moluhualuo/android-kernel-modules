import struct

img = open('/mnt/d/xianmu/nh/android-kernel/build/_img/boot_kernel.bin', 'rb').read()
print('image size = 0x%x' % len(img))
cands = [0x109eaa9, 0x152260e, 0x1624f01, 0x1981718]
for q in cands:
    lo = max(0, q - 48)
    ctx = img[lo:q + 48]
    print('\n--- 0x%x ---' % q)
    print('  ascii: %r' % ctx)
    # is it inside a NUL-separated symbol-name run?
    start = q
    while start > 0 and img[start - 1] != 0:
        start -= 1
    end = q
    while end < len(img) and img[end] != 0:
        end += 1
    run = img[max(0, start - 200):min(len(img), end + 200)]
    printable = sum(1 for c in run if 32 <= c < 127)
    print('  name-run: %r..%r  printable%%=%.0f' % (img[start:q], img[q + 13:end], 100.0 * printable / len(run)))
    print('  run start=0x%x end=0x%x len=%d' % (start, end, end - start))