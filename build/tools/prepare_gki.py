#!/usr/bin/env python3
"""Fetch pinned official GKI inputs and build a fresh, isolated kernel output."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request

from ko_audit import parse_config, read_kmi, sha256

KERNEL = "https://android.googlesource.com/kernel/common"
CLANG = "https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86"


def download(item, out):
    path = out / item["file"]
    digest = hashlib.sha256()
    size = 0
    print("Downloading", item["url"], flush=True)
    with urllib.request.urlopen(item["url"], timeout=180) as response, path.open("xb") as handle:
        while chunk := response.read(1024 * 1024):
            handle.write(chunk)
            digest.update(chunk)
            size += len(chunk)
            if size % (32 * 1024 * 1024) == 0:
                print(f"{path.name}: {size // (1024 * 1024)} MiB", flush=True)
    return {**item, "sha256": digest.hexdigest(), "size": size}


def fetch(args):
    if not re.fullmatch(r"[0-9a-f]{12,40}", args.revision):
        raise ValueError("--revision must identify an immutable kernel git commit")
    revision = args.revision
    clang_revision = "refs/heads/android14-release"
    args.out.mkdir(parents=True, exist_ok=False)
    items = [{"file": "kernel.tar.gz", "url": KERNEL + "/+archive/" + revision + ".tar.gz"},
             {"file": "clang.tar.gz", "url": CLANG + "/+archive/" + clang_revision + "/clang-r487747c.tar.gz"}]
    metadata = {"schema_version": 1, "kernel_revision": revision, "clang_revision": clang_revision,
                "clang_version": "r487747c", "archives": [], "status": "fetching"}
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            for item in pool.map(lambda item: download(item, args.out), items):
                metadata["archives"].append(item)
        metadata["status"] = "downloaded"
    except Exception as exc:
        metadata.update(status="failed", error=str(exc))
        raise
    finally:
        (args.out / "inputs.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2), flush=True)


def build_kernel(args):
    if os.name == "nt":
        raise ValueError("Run build-kernel in WSL/Linux")
    metadata = json.loads(args.inputs.read_text(encoding="utf-8"))
    if metadata.get("status") != "downloaded":
        raise ValueError("Official inputs have not finished downloading")
    args.work.mkdir(parents=True, exist_ok=False)
    source, clang, output = (args.work / name for name in ("source", "clang", "out"))
    source.mkdir()
    clang.mkdir()
    output.mkdir()
    for item in metadata["archives"]:
        archive = args.inputs.parent / item["file"]
        if sha256(archive) != item["sha256"]:
            raise ValueError("Archive hash mismatch: " + str(archive))
        destination = source if item["file"] == "kernel.tar.gz" else clang
        print("Extracting", archive.name, flush=True)
        with tarfile.open(archive) as handle:
            handle.extractall(destination, filter="data")
    compiler = str(clang / "bin") + "/"
    print(subprocess.check_output([compiler + "clang", "--version"], text=True).splitlines()[0], flush=True)
    version = {}
    for line in (source / "Makefile").read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            if key.strip() in ("VERSION", "PATCHLEVEL", "SUBLEVEL"):
                version[key.strip()] = value.strip()
    series = ".".join(version[key] for key in ("VERSION", "PATCHLEVEL", "SUBLEVEL"))
    commit = metadata["kernel_revision"][:12]
    if not args.release.startswith(series + "-") or "-g" + commit not in args.release:
        raise ValueError("Requested release does not identify the downloaded official kernel revision")
    # Kbuild uses .scmversion for source archives that do not include .git.
    (source / ".scmversion").write_text(args.release[len(series):] + "\n", encoding="utf-8")
    (source / "source-origin.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    shutil.copyfile(args.config, output / ".config")
    config = parse_config((output / ".config").read_text(encoding="utf-8"))
    if config.get("CONFIG_TRIM_UNUSED_KSYMS") == "y":
        whitelist = config.get("CONFIG_UNUSED_KSYMS_WHITELIST", "").strip('"')
        if whitelist != "abi_symbollist.raw":
            raise ValueError("This recipe supports the recorded abi_symbollist.raw whitelist only")
        symbols = "\n".join(sorted(read_kmi(source / "android/abi_gki_aarch64"))) + "\n"
        (source / whitelist).write_text(symbols, encoding="utf-8")
        (output / whitelist).write_text(symbols, encoding="utf-8")
    command = ["make", "-C", str(source), "O=" + str(output), "ARCH=arm64", "LLVM=" + compiler]
    args.report.mkdir(parents=True, exist_ok=True)
    log = args.report / "kernel-build.log"
    with log.open("x", encoding="utf-8") as handle:
        for targets in (["olddefconfig"], ["-j" + str(args.jobs), "vmlinux", "modules_prepare"]):
            print("Running", " ".join(targets), "log:", log, flush=True)
            subprocess.run(command + targets, stdout=handle, stderr=subprocess.STDOUT, check=True)
    # A vmlinux-only build emits vmlinux.symvers; external-module modpost reads Module.symvers.
    shutil.copyfile(output / "vmlinux.symvers", output / "Module.symvers")
    specification = {"schema_version": 1, "builds": [{"target": "android14-6.1-arm64-4k",
                     "kernel_out": str(output), "llvm": compiler, "expected_release": args.release}]}
    (args.report / "build-inputs.json").write_text(json.dumps(specification, indent=2) + "\n", encoding="utf-8")
    print("KERNEL OUTPUT:", output, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("fetch")
    sub.add_argument("--revision", default="0c3d559bcd85")
    sub.add_argument("--out", type=Path, required=True)
    sub = commands.add_parser("build-kernel")
    sub.add_argument("--inputs", type=Path, required=True)
    sub.add_argument("--config", type=Path, required=True)
    sub.add_argument("--work", type=Path, required=True)
    sub.add_argument("--report", type=Path, required=True)
    sub.add_argument("--release", default="6.1.138-android14-11-g0c3d559bcd85-ab14529422")
    sub.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    if getattr(args, "jobs", 1) < 1:
        parser.error("--jobs must be positive")
    try:
        if args.command == "fetch":
            fetch(args)
        else:
            build_kernel(args)
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
