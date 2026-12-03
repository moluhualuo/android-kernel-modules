#!/usr/bin/env python3
"""Source-contract checks only; these do not compile or load a kernel module."""
from pathlib import Path
import sys


def main():
    root = Path(sys.argv[1]).resolve()
    baseline = Path(__file__).resolve().parent / "baseline"
    c = (root / "appmem.c").read_text(encoding="utf-8")
    config = (root / "Kconfig").read_text(encoding="utf-8")
    original = (baseline / "appmem.c").read_text(encoding="utf-8")
    checks = {
        "module initialization": "module_init(appmem_init);" in c,
        "module cleanup": "module_exit(appmem_exit);" in c and "misc_deregister(&appmem_device);" in c,
        "module reference pin": ".owner = THIS_MODULE" in c,
        "tristate configuration": 'tristate "' in config and "MODULES" in config,
        "device permissions": ".mode = 0600" in c,
        "unchanged memory access implementation": c.split("static int __init appmem_init")[0] == original.split("static int __init appmem_init")[0],
        "unchanged ioctl ABI": (root / "appmem.h").read_bytes() == (baseline / "appmem.h").read_bytes(),
        "unchanged client": (root / "appmemctl.c").read_bytes() == (baseline / "appmemctl.c").read_bytes(),
        "Kbuild module selection": (root / "Kbuild").is_file() and "obj-$(CONFIG_APPMEM_DEBUG) += appmem.o" in (root / "Kbuild").read_text(encoding="utf-8"),
    }
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")
    print("Kernel compilation and device behavior: NOT RUN")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
