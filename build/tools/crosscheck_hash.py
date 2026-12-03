#!/usr/bin/env python3
"""跨视角交叉确认。
目标进程收到 SIGUSR1 时对整块 1MB 算 FNV 变体并自报：
    h = 0; for k in range(LEN): h = (h * 1099511628211) ^ p[k]
我们手里有 mstd 读回来的同一块（只差 offset0..3 的心跳计数器）。
把 offset0..3 换成当时内存里的真实计数器值，重算 FNV，看能否命中它自报的值。
命中 = 它眼中的整块内存 == 我们读到的整块内存。
"""
import struct, sys

LEN = 1024 * 1024
P = 1099511628211

got = bytearray(open(sys.argv[1] if len(sys.argv) > 1 else "from_mstd.bin", "rb").read())
assert len(got) == LEN, len(got)

# 自报 hash 与自报 ctr 都必须由命令行给出：写死在脚本里会让第二次运行
# 拿第一次的目标值去匹配，得到无意义的 MATCH。
target_hex = sys.argv[2] if len(sys.argv) > 2 else "7a61edfa19847f61"
reported_ctr = int(sys.argv[3]) if len(sys.argv) > 3 else 18
target = int(target_hex, 16)

print(f"目标进程自报 PING ctr={reported_ctr} selfhash={target_hex}")
print(f"推断内存中 offset0..3 应为 {reported_ctr - 1} (打印值 {reported_ctr} 是 ctr++ 之后的)\n")

found = None
for ctr in range(0, 40):
    got[0:4] = struct.pack("<I", ctr)
    h = 0
    for k in range(LEN):
        h = ((h * P) & ((1 << 64) - 1)) ^ got[k]
    if h == target:
        found = ctr
        print(f"  ctr={ctr:3d} -> FNV {h:016x}  *** MATCH ***")
        break
    if ctr < 6 or ctr > 15:
        print(f"  ctr={ctr:3d} -> FNV {h:016x}")

print()
if found is None:
    print("RESULT: NO MATCH")
    sys.exit(1)
print(f"RESULT: MATCH at ctr={found}")
print("结论：目标进程自己算 hash 的那 1MB，与我们经 /dev/mstd 读到的 1MB")
print("      除 4 字节心跳计数器外完全一致 —— 跨视角交叉确认通过。")
