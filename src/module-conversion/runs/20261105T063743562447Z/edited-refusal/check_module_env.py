#!/usr/bin/env python3
"""Check fragile module dependencies without changing a kernel or device."""
import argparse
from pathlib import Path
import sys

REQUIRED_SYMBOLS = ("mm_access", "access_remote_vm")


def check_kernel(kernel_out, kmi_list=None):
    root = Path(kernel_out).resolve()
    errors, notes = [], [f"Kernel output: {root}"]
    config_path = root / ".config"
    symvers_path = root / "Module.symvers"
    if not (root / "Makefile").is_file():
        errors.append("Kernel output lacks Makefile; use a configured kernel build directory")
    config = {}
    if not config_path.is_file():
        errors.append("Missing .config")
    else:
        for line in config_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("CONFIG_") and "=" in line:
                key, value = line.split("=", 1)
                config[key] = value
        for key in ("CONFIG_MODULES", "CONFIG_MMU"):
            if config.get(key) != "y":
                errors.append(f"{key}=y is required")
        for key in ("CONFIG_ARM64", "CONFIG_COMPAT", "CONFIG_MODVERSIONS",
                    "CONFIG_MODULE_SIG", "CONFIG_MODULE_SIG_FORCE",
                    "CONFIG_CFI_CLANG", "CONFIG_LTO_CLANG"):
            notes.append(f"{key}={config.get(key, 'n / absent')}")
    symbols = {}
    if not symvers_path.is_file():
        errors.append("Missing Module.symvers; modules_prepare alone is insufficient")
    else:
        for line in symvers_path.read_text(encoding="utf-8").splitlines():
            fields = line.split()
            if len(fields) >= 4:
                symbols[fields[1]] = fields
        for symbol in REQUIRED_SYMBOLS:
            fields = symbols.get(symbol)
            if fields is None:
                errors.append(f"Unexported or unavailable required symbol: {symbol}")
            else:
                notes.append(f"Export: {' '.join(fields)}")
                if fields[2] != "vmlinux":
                    errors.append(f"{symbol} comes from {fields[2]}, not vmlinux; dependency needs review")
                if len(fields) >= 5 and fields[4]:
                    errors.append(f"{symbol} has namespace {fields[4]}; add a target-version-correct import first")
    if kmi_list is not None:
        path = Path(kmi_list)
        if not path.is_file():
            errors.append(f"Missing KMI symbol list: {path}")
        else:
            allowed = set()
            for line in path.read_text(encoding="utf-8").splitlines():
                token = line.split("#", 1)[0].strip()
                if token and not token.startswith("["):
                    allowed.update(token.split())
            for symbol in REQUIRED_SYMBOLS:
                if symbol not in allowed:
                    errors.append(f"Required symbol absent from supplied KMI list: {symbol}")
    else:
        notes.append("KMI list NOT CHECKED; GKI/vendor compatibility remains unverified")
    notes.append("This checks two fragile dependencies, not every compiler-generated import")
    notes.append("MODPOST, signing, vermagic, CFI/LTO and device testing remain required")
    return errors, notes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--kmi-list")
    args = parser.parse_args()
    try:
        errors, notes = check_kernel(args.kernel_out, args.kmi_list)
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    for note in notes:
        print(note)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print("BLOCKED" if errors else "PREFLIGHT PASS (not a build/load result)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
