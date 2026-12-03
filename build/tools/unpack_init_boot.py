#!/usr/bin/env python3
"""解 Android init_boot ramdisk：LZ4 legacy -> cpio(newc) -> 提取 lib/modules/*.ko"""
import struct, os, sys

SRC = r"D:\xianmu\nh\android-kernel\build\_img\ramdisk.bin"
OUT = r"D:\xianmu\nh\android-kernel\build\_img\ramdisk"

def lz4_legacy_decompress(data):
    if data[:4] != b"\x02\x21\x4c\x18":
        raise SystemExit("not lz4 legacy: %r" % data[:4])
    ip = 4
    out = bytearray()
    while ip + 4 <= len(data):
        (bsize,) = struct.unpack_from("<I", data, ip); ip += 4
        if bsize == 0:
            break
        block = data[ip:ip + bsize]; ip += bsize
        i = 0
        while i < len(block):
            token = block[i]; i += 1
            lit_len = token >> 4
            if lit_len == 15:
                while True:
                    b = block[i]; i += 1
                    lit_len += b
                    if b != 255:
                        break
            out += block[i:i + lit_len]; i += lit_len
            if i >= len(block):
                break
            (offset,) = struct.unpack_from("<H", block, i); i += 2
            mlen = token & 0xF
            if mlen == 15:
                while True:
                    b = block[i]; i += 1
                    mlen += b
                    if b != 255:
                        break
            mlen += 4
            start = len(out) - offset
            if start < 0:
                raise SystemExit("bad match offset")
            for k in range(mlen):
                out.append(out[start + k])
    return bytes(out)

def cpio_extract(blob, outdir):
    files = []
    p = 0
    while p + 110 <= len(blob):
        if blob[p:p + 6] not in (b"070701", b"070702"):
            break
        f = [int(blob[p + 6 + i * 8:p + 6 + (i + 1) * 8], 16) for i in range(13)]
        ino, mode, uid, gid, nlink, mtime, size = f[0], f[1], f[2], f[3], f[4], f[5], f[6]
        devmaj, devmin, rdevmaj, rdevmin, namesize, chksum = f[7], f[8], f[9], f[10], f[11], f[12]
        name = blob[p + 110:p + 110 + namesize - 1].decode("utf-8", "replace")
        hdr = 110 + namesize
        hdr = (hdr + 3) & ~3
        data = blob[p + hdr:p + hdr + size]
        nxt = (p + hdr + size + 3) & ~3
        if name == "TRAILER!!!":
            break
        files.append((name, mode, size, data))
        p = nxt
    return files

print("decompressing...")
raw = lz4_legacy_decompress(open(SRC, "rb").read())
print("cpio size:", len(raw), "magic:", raw[:6])
files = cpio_extract(raw, OUT)
print("entries:", len(files))
mods = [f for f in files if f[0].startswith("lib/modules/") and f[0].endswith(".ko")]
print("module count:", len(mods))
os.makedirs(OUT, exist_ok=True)
other = []
for name, mode, size, data in files:
    if name.startswith("lib/modules/"):
        dst = os.path.join(OUT, name.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(data)
    elif name.startswith("lib/modules/") or "modules" in name:
        other.append(name)
for n, m, s, d in mods[:200]:
    print("  %-52s %8d" % (n, s))
print("--- modules.* metadata ---")
for name, mode, size, data in files:
    if "/modules." in name or name.endswith("modules.load") or name.endswith("modules.dep") or name.endswith("modules.alias"):
        print("  %-52s %8d" % (name, size))