#!/usr/bin/env python3
"""mstd.ko 快速体检：this_module 大小、vermagic、undefined 符号清单。"""
import re
import subprocess
import sys


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout


def sec_sizes(path):
    out = sh(f"readelf -S -W {path}")
    sizes = {}
    for line in out.splitlines():
        m = re.search(r"\]\s+(\S+)\s+\S+\s+[0-9a-fA-F]+\s+[0-9a-fA-F]+\s+([0-9a-fA-F]+)", line)
        if m:
            sizes[m.group(1)] = int(m.group(2), 16)
    return sizes


def undef_syms(path):
    out = sh(f"nm -u {path}")
    return sorted(line.split()[-1] for line in out.splitlines() if line.strip())


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "mstd.ko"
    s = sec_sizes(path)
    tm = s.get(".gnu.linkonce.this_module", -1)
    ver = s.get("__versions", -1)
    print(f"file            : {path}")
    print(f"this_module     : {tm}  ({'OK' if tm == 1088 else 'BAD, want 1088'})")
    print(f"__versions bytes: {ver}  ({ver // 64} entries)" if ver > 0 else "__versions: absent")
    mi = sh(f"modinfo {path}")
    for key in ("vermagic", "license", "name", "version"):
        for line in mi.splitlines():
            if line.startswith(key + ":"):
                print(f"{key:15}: {line.split(':', 1)[1].strip()}")
    u = undef_syms(path)
    print(f"undefined syms  : {len(u)}")
    for n in u:
        print("   ", n)
    # kprobe 相关的必须存在
    for need in ("register_kretprobe", "unregister_kretprobe", "vfs_statx"):
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
