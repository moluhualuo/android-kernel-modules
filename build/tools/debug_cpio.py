import struct, os
SRC = r"D:\xianmu\nh\android-kernel\build\_img\ramdisk.bin"
blob = open(SRC, "rb").read()
ip = 4; out = bytearray()
while ip + 4 <= len(blob):
    (bsize,) = struct.unpack_from("<I", blob, ip); ip += 4
    if bsize == 0: break
    block = blob[ip:ip + bsize]; ip += bsize
    i = 0
    while i < len(block):
        token = block[i]; i += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = block[i]; i += 1; lit += b
                if b != 255: break
        out += block[i:i + lit]; i += lit
        if i >= len(block): break
        (off,) = struct.unpack_from("<H", block, i); i += 2
        ml = token & 0xF
        if ml == 15:
            while True:
                b = block[i]; i += 1; ml += b
                if b != 255: break
        ml += 4
        s = len(out) - off
        for k in range(ml): out.append(out[s + k])
raw = bytes(out)
print("raw", len(raw), "magic", raw[:8])
p = 0; n = 0
while p + 110 <= len(raw):
    if raw[p:p + 6] != b"070701":
        print("STOP at", p, "next magic", raw[p:p + 12])
        break
    f = [int(raw[p + 6 + j * 8:p + 6 + (j + 1) * 8], 16) for j in range(13)]
    name = raw[p + 110:p + 110 + f[11] - 1].decode("utf-8", "replace")
    hdr = (110 + f[11] + 3) & ~3
    print("%3d off=%-8d %-50s size=%d" % (n, p, name, f[6]))
    n += 1
    if name == "TRAILER!!!":
        break
    p = (p + hdr + f[6] + 3) & ~3