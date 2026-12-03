#!/usr/bin/env python3
"""Restore only recorded source files after path and content validation."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def restore(target):
    artifacts = Path(__file__).resolve().parent
    workspace = artifacts.parent
    target = Path(target).resolve()
    if target != workspace / "appmem-module" and not target.is_relative_to(artifacts / "runs"):
        raise ValueError("Target must be appmem-module or a verification copy inside module-conversion/runs")
    if not target.is_dir():
        raise ValueError("Target directory does not exist")
    manifest = json.loads((artifacts / "MANIFEST.json").read_text(encoding="utf-8"))
    baseline = artifacts / "baseline"
    for name, record in manifest["files"].items():
        if Path(name).name != name:
            raise ValueError(f"Unsafe manifest path: {name}")
        path = target / name
        if path.is_symlink() or not path.resolve().is_relative_to(target):
            raise ValueError(f"Unsafe target file path: {path}")
        if not path.is_file() or sha(path) != record["modified_sha256"]:
            raise ValueError(f"Target was edited or is missing: {name}; no files changed")
        if record["baseline_sha256"] is not None:
            source = baseline / name
            if source.is_symlink() or not source.is_file() or sha(source) != record["baseline_sha256"]:
                raise ValueError(f"Invalid baseline: {name}; no files changed")
    for name, record in manifest["files"].items():
        path = target / name
        if record["baseline_sha256"] is None:
            path.unlink()
            print(f"REMOVED recorded addition: {name}")
        else:
            shutil.copy2(baseline / name, path)
            if sha(path) != record["baseline_sha256"]:
                raise OSError(f"Restored hash mismatch: {name}")
            print(f"RESTORED: {name} SHA256={sha(path)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True)
    args = parser.parse_args()
    try:
        restore(args.target)
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
