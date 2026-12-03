#!/usr/bin/env python3
"""Preflight the current module's runtime dependencies and kernel ABI."""
import argparse
from pathlib import Path
import sys

TOOLS = Path(__file__).resolve().parents[2] / "build/tools"
sys.path.insert(0, str(TOOLS))
from driver_matrix import preflight
from ko_audit import read_kmi


def check_kernel(kernel_out, kmi_list=None, target="android14-6.1-arm64-4k",
                 llvm="1", expected_release=None, check_compiler=False):
    result = preflight(kernel_out, target, expected_release, llvm, check_compiler)
    errors = list(result["errors"])
    notes = [f"Kernel output: {result['kernel_out']}", f"Target: {target}"]
    if result.get("kernel"):
        notes.append(f"Release: {result['kernel']['release']}")
    if kmi_list is not None:
        allowed = read_kmi(kmi_list)
        notes.append(f"KMI list parsed: {len(allowed)} symbols; compiled imports are audited after build")
    else:
        notes.append("KMI import list NOT CHECKED")
    notes.append("Private runtime dependencies require an exact-kernel build; stable KMI is not claimed")
    notes.append("Artifact CRC/layout audits and device testing remain required")
    return errors, notes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--kmi-list")
    parser.add_argument("--target", default="android14-6.1-arm64-4k")
    parser.add_argument("--llvm", default="1")
    parser.add_argument("--expected-release")
    parser.add_argument("--check-compiler", action="store_true")
    args = parser.parse_args()
    try:
        errors, notes = check_kernel(args.kernel_out, args.kmi_list, args.target,
                                    args.llvm, args.expected_release, args.check_compiler)
    except (OSError, ValueError, UnicodeError) as exc:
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
