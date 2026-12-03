#!/usr/bin/env python3
"""
align-crc.py — 把内核树 Module.symvers 的 CRC 对齐到设备真实值。

背景
----
CONFIG_MODVERSIONS=y 的内核在加载外部模块时，会拿模块 __versions 段里的
CRC 与内核导出表比对，不一致即拒绝：

    <mod>: disagrees about version of symbol <sym>
    <mod>: Unknown symbol <sym> (err -22)

CRC 由 genksyms 从「符号的类型签名」算出。凡签名涉及结构体布局的符号，其
CRC 会随编译器版本（CONFIG_CC_VERSION_TEXT）、BTF、TRIM_UNUSED_KSYMS 等
变化。实测本机 clang 21.1.8 与设备 Android clang 17.0.2 之间：

  指针型签名  → CRC 天然一致（capable / memcpy / mutex_lock / kfree ...）
  结构体型签名 → CRC 必然不同（kmalloc_trace / misc_register / param_ops_charp ...）

因此用「设备自带的 .ko 模块」反解真值：每个厂商/GKI 模块的 __versions 段
就是它构建时使用的内核导出表，CRC 与设备内核完全一致。汇总几百个模块即可
覆盖绝大多数导出符号。

用法
----
  python3 align-crc.py --oracle-dir vmods --tree /root/kbuild/gki-6.1.138
  python3 align-crc.py --oracle-dir vmods --tree ... --dry-run

输出
----
  重写 <tree>/Module.symvers，并备份原文件为 Module.symvers.<timestamp>.bak
  同时写出 crc-report.txt 记录每条改动。
"""

import argparse
import glob
import json
import os
import re
import struct
import subprocess
import sys
import time

MODULE_NAME_LEN = 56
VER_LEN = 8 + MODULE_NAME_LEN  # struct modversion_info: unsigned long crc; char name[56]


def read_versions(path):
    """解析 .ko 的 __versions 段 → [(sym, crc), ...]。"""
    try:
        out = subprocess.run(
            ["readelf", "-x", "__versions", path],
            capture_output=True, text=True, timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []

    buf = bytearray()
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("0x"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        for tok in parts[1:]:
            if len(tok) == 8 and re.fullmatch(r"[0-9a-f]{8}", tok):
                buf += bytes.fromhex(tok)

    out_list = []
    for off in range(0, len(buf) - VER_LEN + 1, VER_LEN):
        crc = struct.unpack("<Q", buf[off:off + 8])[0]
        raw = buf[off + 8:off + VER_LEN].split(b"\x00")[0]
        try:
            name = raw.decode("ascii")
        except UnicodeDecodeError:
            continue
        if name:
            out_list.append((name, crc))
    return out_list


def build_oracle(patterns):
    """汇总所有模块的 __versions → {sym: crc}，冲突时保留首发值并计数。"""
    oracle = {}
    conflicts = {}
    parsed = 0
    files = []
    for pat in patterns:
        files.extend(sorted(glob.glob(pat)))

    for path in files:
        vers = read_versions(path)
        if not vers:
            continue
        parsed += 1
        for name, crc in vers:
            if name in oracle and oracle[name] != crc:
                conflicts.setdefault(name, set()).add(crc)
                continue
            oracle[name] = crc
    return oracle, conflicts, parsed, len(files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oracle-dir", default="vmods",
                    help="设备模块目录（glob 前缀），会匹配 */*.ko")
    ap.add_argument("--extra-ko", nargs="*", default=[],
                    help="额外的参照 .ko（例如 ref-gki-*.ko）")
    ap.add_argument("--tree", required=True, help="内核构建树（含 Module.symvers）")
    ap.add_argument("--ko", nargs="*", default=[],
                    help="需要校验的产出 .ko，用于打印逐符号状态")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    patterns = [os.path.join(args.oracle_dir, "*.ko")] + args.extra_ko
    oracle, conflicts, parsed, total = build_oracle(patterns)
    print("oracle: 解析 %d/%d 个模块，覆盖 %d 个导出符号" % (parsed, total, len(oracle)))
    if conflicts:
        print("警告: %d 个符号在不同模块中 CRC 不一致（已跳过）" % len(conflicts))

    symvers = os.path.join(args.tree, "Module.symvers")
    if not os.path.exists(symvers):
        sys.exit("找不到 %s" % symvers)

    lines, report = [], []
    patched = same = unknown = 0
    for line in open(symvers):
        raw = line.rstrip("\n")
        f = raw.split("\t")
        while f and f[-1] == "":
            f.pop()
        if len(f) < 4:
            lines.append(raw + "\n")
            continue
        name = f[1]
        if name in conflicts:
            unknown += 1
        elif name in oracle:
            want = oracle[name]
            have = int(f[0], 16)
            if have != want:
                report.append("%-42s %08x -> %08x" % (name, have, want))
                f[0] = "0x%08x" % want
                patched += 1
            else:
                same += 1
        else:
            unknown += 1
        # modpost 要求每行恰好 4 个 tab（第 5 字段是 namespace，可为空）
        while len(f) < 5:
            f.append("")
        lines.append("\t".join(f) + "\n")

    print("Module.symvers: 修正 %d / 已一致 %d / 无参照 %d" % (patched, same, unknown))

    if args.ko:
        print()
        print("%-42s %-11s %-11s %s" % ("SYMBOL", "KO", "DEVICE", "STATE"))
        need = {}
        for ko in args.ko:
            for n, c in read_versions(ko):
                need[n] = c
        bad = []
        for n, c in sorted(need.items()):
            d = oracle.get(n)
            if d is None:
                st = "NO-REF"
                bad.append((n, "NO-REF"))
            elif d == c:
                st = "OK"
            else:
                st = "CRC-DIFF"
                bad.append((n, "CRC-DIFF"))
            print("%-42s 0x%08x  0x%08x  %s" % (n, c, d if d is not None else 0, st))
        print()
        print("待解决: %d" % len(bad))
        for n, why in bad:
            print("  %-40s %s" % (n, why))

    if args.dry_run:
        print("\n[dry-run] 未写入")
        return

    bak = "%s.%s.bak" % (symvers, time.strftime("%Y%m%d-%H%M%S"))
    os.rename(symvers, bak)
    with open(symvers, "w") as fp:
        fp.writelines(lines)
    print("\n已写入 %s（备份 %s）" % (symvers, bak))

    rpt = os.path.join(os.getcwd(), "crc-report.txt")
    with open(rpt, "w") as fp:
        fp.write("# oracle: %d modules, %d symbols\n" % (parsed, len(oracle)))
        fp.write("# patched %d, already-ok %d, no-ref %d\n\n" % (patched, same, unknown))
        fp.write("\n".join(report) + "\n")
    print("改动明细 %s" % rpt)


if __name__ == "__main__":
    main()
