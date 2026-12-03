#!/bin/bash
cd /mnt/d/xianmu/nh/android-kernel/build/dist/fallback || exit 1
for f in *.ko; do
  echo "== $f"
  readelf -h "$f" | grep -E 'Magic|Machine|Type:'
  readelf -S -W "$f" | awk '/this_module|__versions/ {print "   ", $2, "size=0x"$6}'
  python3 - "$f" <<'EOF'
import struct, sys
p = sys.argv[1]
b = open(p, 'rb').read()
off, = struct.unpack_from('<Q', b, 0x28)
es, en, si = struct.unpack_from('<HHH', b, 0x3A)
sh = b[off:off + es * en]
_n, _t, _f, _a, so, ss, _l, _i, _al, _e = struct.unpack_from('<IIQQQQIIQQ', sh, si * es)
st = b[so:so + ss]
def nm(x):
    e = st.find(b'\0', x)
    return st[x:e].decode()
for i in range(en):
    n, t, fl, a, o, sz, l, inf, al, ent = struct.unpack_from('<IIQQQQIIQQ', sh, i * es)
    if nm(n) == '__versions':
        step = ent or 64
        names = [bytes(b[o + j * step + 8:o + j * step + step]).split(b'\0')[0].decode('ascii', 'replace')
                 for j in range(sz // step)]
        print('    entries=%d blank=%d first3=%s' % (len(names), names.count(''), names[:3]))
EOF
done