#!/usr/bin/env python3
"""独立重算 xorshift64* 序列，与 mstd 读回来的 1MB 逐字节比对。
不依赖 truth.bin 这个中间产物——纯数学复算，最强证据。"""
import sys

LEN = 1024 * 1024
M64 = (1 << 64) - 1

s = 0x123456789abcdef
buf = bytearray()
while len(buf) < LEN:
    s ^= s >> 12
    s &= M64
    s ^= (s << 25) & M64
    s &= M64
    s ^= s >> 27
    s &= M64
    v = (s * 0x2545F4914F6CDD1D) & M64
    buf += v.to_bytes(8, "little")
expected = bytes(buf[:LEN])

path = sys.argv[1] if len(sys.argv) > 1 else "from_mstd.bin"
got = open(path, "rb").read()
print(f"expected(recomputed) len={len(expected)}")
print(f"got(from mstd)       len={len(got)}")

if len(got) != LEN:
    print("LEN MISMATCH")
    sys.exit(1)

# offset 0..3 是测试进程的心跳计数器，不属于填充数据
import struct
ctr = struct.unpack("<I", got[0:4])[0]
print(f"offset0..3 心跳计数器 = {ctr} (不在比对范围)")

diff = 0
first = None
for i in range(4, LEN):
    if got[i] != expected[i]:
        diff += 1
        if first is None:
            first = i
print(f"比对区间 [4, {LEN}) = {LEN-4} bytes")
if diff == 0:
    print("RESULT: 100% IDENTICAL — 零字节差异")
    # 抽样打印，肉眼可核
    print("前 3 个采样点 (offset: expected / got):")
    for off in (64, 4096, LEN - 64):
        print(f"  {off:8d}: {expected[off:off+16].hex()} / {got[off:off+16].hex()}")
else:
    print(f"RESULT: {diff} bytes differ, first at {first}")
    sys.exit(1)
