import struct, os
RAW = r"D:\xianmu\nh\android-kernel\build\_img\ramdisk.bin"
OUT = r"D:\xianmu\nh\android-kernel\build\_img\extracted"

# --- lz4 legacy ---
blob = open(RAW, "rb").read()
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

os.makedirs(OUT, exist_ok=True)
p = 0
while p + 110 <= len(raw):
    if raw[p:p + 6] != b"070701": break
    f = [int(raw[p + 6 + j * 8:p + 6 + (j + 1) * 8], 16) for j in range(13)]
    name = raw[p + 110:p + 110 + f[11] - 1].decode("utf-8", "replace")
    hdr = (110 + f[11] + 3) & ~3
    data = raw[p + hdr:p + hdr + f[6]]
    if name == "TRAILER!!!": break
    if f[6] > 0 and (name.endswith(".ko") or name.endswith(".prop") or name.endswith(".rc")):
        dst = os.path.join(OUT, os.path.basename(name))
        open(dst, "wb").write(data)
        print("saved %-24s %8d -> %s" % (name, len(data), dst))
    p = (p + hdr + f[6] + 3) & ~3

# --- kernelsu.ko 关键属性 ---
def analyze(path):
    b = open(path, "rb").read()
    e_shoff, = struct.unpack_from("<Q", b, 0x28)
    es, en, si = struct.unpack_from("<HHH", b, 0x3A)
    fh = open(path, "rb"); fh.seek(e_shoff); h = fh.read(es * en)
    S = []
    for i in range(en):
        n, t, fl, a, o, sz, l, inf, al, ent = struct.unpack_from("<IIQQQQIIQQ", h, i * es)
        S.append((n, t, o, sz, ent))
    _n, _t, _fl, _a, so, ss, _l, _inf, _al, _ent = struct.unpack_from("<IIQQQQIIQQ", h, si * es)
    fh.seek(so); st = fh.read(ss)
    def nm(x):
        e = st.find(b"\0", x); return st[x:e].decode()
    d = {nm(n): (o, sz, ent) for n, t, o, sz, ent in S}
    print("\n== %s ==" % os.path.basename(path))
    print("  this_module size =", d.get(".gnu.linkonce.this_module", (0, -1, 0))[1])
    # modinfo
    o, sz, _ = d.get(".modinfo", (0, 0, 0))
    info = {}
    for it in b[o:o + sz].split(b"\0"):
        if b"=" in it:
            k, v = it.split(b"=", 1); info[k.decode()] = v.decode("ascii", "replace")
    for k in ("name", "vermagic", "license", "depends", "srcversion", "scmversion"):
        if k in info: print("  %-10s %s" % (k, info[k]))
    # module_layout crc
    o, sz, ent = d.get("__versions", (0, 0, 0))
    step = ent or 64
    for i in range(sz // step):
        crcv = struct.unpack_from("<Q", b, o + i * step)[0] & 0xffffffff
        name = b[o + i * step + 8:o + i * step + step].split(b"\0")[0].decode("ascii", "replace")
        if name == "module_layout":
            print("  module_layout crc = 0x%08x" % crcv)
    print("  __versions entries =", sz // step)

for name in ("kernelsu.ko",):
    p = os.path.join(OUT, name)
    if os.path.exists(p): analyze(p)

bp = os.path.join(OUT, "build.prop")
if os.path.exists(bp):
    print("\n== build.prop ==")
    for line in open(bp, encoding="utf-8", errors="replace"):
        if any(k in line for k in ("version", "fingerprint", "product", "device", "kernel")):
            print("  " + line.rstrip())