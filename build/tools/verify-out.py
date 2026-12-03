#!/usr/bin/env python3
"""verify-out.py — 交付目录自检（四步质量门的「存在性 + 格式/行为」两步）

检查项：
  1. SHA256SUMS 每一条重新计算并比对（不多不少）
  2. 每个 .ko 的 this_module == 1088（设备 ABI 基线）
  3. 每个 .ko 的 vermagic 逐字节等于设备 uname -r 全串 + 特性位
  4. 每个 .ko 的 module name 与文件名前缀一致
  5. 每个用户态二进制是 aarch64 ELF
  6. 每个 shell 脚本能被 `bash -n` / `sh -n` 解析
"""
import hashlib
import os
import struct
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))          # build/tools
_BUILD = os.path.dirname(_HERE)                             # build
PLAT_DIR = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(
    _BUILD, "out", "peridot-6.1.138-android14-11-a16sdk36")
KVER_FULL = "6.1.138-android14-11-g0c3d559bcd85-ab14529422"
FEATURES = " SMP preempt mod_unload modversions aarch64"
EXPECT_TM = 1088

fails, warns, oks = [], [], 0


def ok(msg):
    global oks
    oks += 1
    print(f"  OK   {msg}")


def bad(msg):
    fails.append(msg)
    print(f"  FAIL {msg}")


def warn(msg):
    warns.append(msg)
    print(f"  WARN {msg}")


def sha256_of(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def sections(d):
    shoff = struct.unpack_from("<Q", d, 0x28)[0]
    shentsize = struct.unpack_from("<H", d, 0x3A)[0]
    shnum = struct.unpack_from("<H", d, 0x3C)[0]
    shstrndx = struct.unpack_from("<H", d, 0x3E)[0]
    raw = [struct.unpack_from("<IIQQQQ", d, shoff + i * shentsize) for i in range(shnum)]
    _, _, _, _, soff, ssize = raw[shstrndx]
    stab = d[soff:soff + ssize]

    def nm(o):
        e = stab.find(b"\0", o)
        return stab[o:e].decode("latin1") if o < len(stab) else ""

    return [(nm(r[0]), r[1], r[2], r[3], r[4], r[5]) for r in raw]


print(f"=== 1. SHA256SUMS 校验 ({PLAT_DIR}) ===")
sums_path = os.path.join(PLAT_DIR, "SHA256SUMS")
listed = {}
for line in open(sums_path, encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip():
        continue
    h, rel = line.split("  ", 1)
    listed[rel] = h

actual = set()
for root, _, files in os.walk(PLAT_DIR):
    for n in files:
        if n == "SHA256SUMS":
            continue
        actual.add(os.path.relpath(os.path.join(root, n), PLAT_DIR).replace("\\", "/"))

if set(listed) != actual:
    for m in sorted(set(listed) - actual):
        bad(f"SHA256SUMS 列了但文件不存在: {m}")
    for m in sorted(actual - set(listed)):
        bad(f"文件存在但 SHA256SUMS 未列: {m}")
else:
    ok(f"清单与目录内容一致（{len(actual)} 个文件）")

for rel, want in sorted(listed.items()):
    p = os.path.join(PLAT_DIR, rel)
    if not os.path.isfile(p):
        continue
    got = sha256_of(p)
    if got != want:
        bad(f"哈希不符 {rel}: 期望 {want[:16]} 实得 {got[:16]}")

if not any("哈希不符" in f for f in fails):
    ok(f"{len(listed)} 条哈希全部复现")

print(f"\n=== 2-4. 内核模块 ABI / vermagic / 模块名 ===")
moddir = os.path.join(PLAT_DIR, "module")
for n in sorted(os.listdir(moddir)):
    if not n.endswith(".ko"):
        continue
    d = open(os.path.join(moddir, n), "rb").read()
    tm = vers = None
    info = {}
    for name, typ, flags, addr, off, size in sections(d):
        if name == ".gnu.linkonce.this_module":
            tm = size
        elif name == "__versions":
            vers = size // 64 if size else 0
        elif name == ".modinfo":
            for item in d[off:off + size].split(b"\0"):
                if b"=" in item:
                    k, v = item.decode("utf-8", "replace").split("=", 1)
                    info[k] = v

    if tm == EXPECT_TM:
        ok(f"{n}: this_module={tm}")
    else:
        bad(f"{n}: this_module={tm}，设备 ABI 要求 {EXPECT_TM}")

    want_vm = KVER_FULL + FEATURES
    if info.get("vermagic") == want_vm:
        ok(f"{n}: vermagic 逐字节匹配设备")
    else:
        bad(f"{n}: vermagic 不符\n         实得 {info.get('vermagic')}\n         应为 {want_vm}")

    stem = n.split("-")[0]
    if info.get("name") == stem:
        ok(f"{n}: 模块内 name={stem}，与文件名前缀一致")
    else:
        bad(f"{n}: 文件名前缀 {stem} 与模块 name={info.get('name')} 不一致")

    if info.get("license") == "GPL":
        ok(f"{n}: license=GPL，__versions={vers} 条")
    else:
        bad(f"{n}: license={info.get('license')}，GPL-only 符号会拒")

print(f"\n=== 5. 用户态二进制架构 ===")
bindir = os.path.join(PLAT_DIR, "bin")
for n in sorted(os.listdir(bindir)):
    p = os.path.join(bindir, n)
    hdr = open(p, "rb").read(64)
    if hdr[:4] != b"\x7fELF":
        bad(f"{n}: 不是 ELF")
        continue
    cls, = struct.unpack_from("<B", hdr, 4)
    mach, = struct.unpack_from("<H", hdr, 0x12)
    if cls == 2 and mach == 183:
        ok(f"{n}: ELF64 aarch64")
    else:
        bad(f"{n}: class={cls} machine={mach}，非 aarch64")

print(f"\n=== 6. shell 脚本语法 ===")
for root, _, files in os.walk(PLAT_DIR):
    for n in sorted(files):
        if not n.endswith(".sh"):
            continue
        p = os.path.join(root, n)
        rel = os.path.relpath(p, PLAT_DIR)
        interp = open(p, encoding="utf-8", errors="replace").readline().strip()
        shell = "sh" if interp.endswith("/sh") else "bash"
        r = subprocess.run([shell, "-n", p], capture_output=True, text=True)
        if r.returncode == 0:
            ok(f"{rel}: {shell} -n 通过")
        else:
            bad(f"{rel}: {shell} -n 失败\n         {(r.stderr or '').strip()[:200]}")

print()
print(f"===== 结果：{oks} 通过 / {len(warns)} 警告 / {len(fails)} 失败 =====")
if fails:
    for f in fails:
        print(f"  ! {f}")
    sys.exit(1)
print("全部通过")
