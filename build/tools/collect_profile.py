#!/usr/bin/env python3
"""Collect Android kernel build facts through ADB without changing the device."""
import argparse
import datetime
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


PROPERTIES = (
    "ro.product.manufacturer", "ro.product.model", "ro.product.device",
    "ro.product.board", "ro.soc.model", "ro.product.cpu.abi",
    "ro.build.version.release", "ro.build.version.sdk",
    "ro.build.version.security_patch", "ro.build.fingerprint",
    "ro.boot.slot_suffix", "ro.boot.flash.locked",
    "ro.boot.verifiedbootstate", "ro.boot.vbmeta.device_state",
)
CONFIG_KEYS = (
    "CONFIG_MODULES", "CONFIG_MODVERSIONS", "CONFIG_MODULE_SIG",
    "CONFIG_MODULE_SIG_FORCE", "CONFIG_LOCALVERSION", "CONFIG_ARM64",
    "CONFIG_LTO_CLANG", "CONFIG_CFI_CLANG", "CONFIG_IKCONFIG_PROC",
    "CONFIG_ARM64_4K_PAGES", "CONFIG_ARM64_16K_PAGES", "CONFIG_ARM64_64K_PAGES",
    "CONFIG_DEBUG_INFO_BTF_MODULES", "CONFIG_KPROBES", "CONFIG_KALLSYMS_ALL",
)


def run_command(command, timeout=15, binary=False):
    record = {"command": command, "executed": False, "exit_code": None}
    data = b""
    try:
        result = subprocess.run(command, capture_output=True, timeout=timeout, check=False)
        data = result.stdout
        record.update(executed=True, exit_code=result.returncode,
                      stderr=result.stderr.decode("utf-8", errors="replace"))
    except subprocess.TimeoutExpired as exc:
        data = exc.stdout or b""
        record.update(executed=True, error=str(exc), timed_out=True,
                      stderr=(exc.stderr or b"").decode("utf-8", errors="replace"))
    except OSError as exc:
        record.update(error=str(exc), stderr="")
    if binary:
        record.update(stdout_bytes=len(data), stdout_sha256=hashlib.sha256(data).hexdigest())
    else:
        record["stdout"] = data.decode("utf-8", errors="replace")
    return record, data


def parse_devices(output):
    devices = {}
    for line in output.splitlines():
        fields = line.strip().split()
        if len(fields) >= 2 and fields[1] in {"device", "offline", "unauthorized", "recovery", "sideload"}:
            devices[fields[0]] = fields[1]
    return devices


def select_device(devices, requested=None):
    if requested:
        if devices.get(requested) != "device":
            raise ValueError(f"Requested device {requested!r} is not ready: {devices.get(requested, 'absent')}")
        return requested
    ready = [serial for serial, state in devices.items() if state == "device"]
    if len(ready) != 1:
        raise ValueError(f"Expected exactly one ready device; found {len(ready)}. Connect/authorize a device or use --serial.")
    return ready[0]


def all_config_values(data):
    text = gzip.decompress(data).decode("utf-8", errors="replace")
    values = {}
    for line in text.splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            key = line[2:-11]
            values[key] = "n"
    return values


def parse_config(data):
    return {key: value for key, value in all_config_values(data).items() if key in CONFIG_KEYS}


def config_fingerprint(data):
    values = {key: value for key, value in all_config_values(data).items() if value != "n"}
    return hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def parse_kernel_identity(release):
    import re
    match = re.match(r"^(\d+)\.(\d+)\.\d+-(android\d+)-(\d+)(?:-|$)", release or "")
    if not match:
        return {"branch": None, "kmi_generation": None}
    major, minor, android, generation = match.groups()
    return {"branch": f"{android}-{major}.{minor}", "kmi_generation": int(generation)}


def collect(adb, serial=None, timeout=15, runner=run_command):
    report = {"schema_version": 2, "status": "incomplete", "devices": {},
              "properties": {}, "kernel": {}, "config": {}, "evidence": [],
              "gki_status": "UNCONFIRMED: match device source and build metadata",
              "image_build": "NOT RUN: device source, stock images and requested feature required"}

    def query(arguments, binary=False):
        record, data = runner(arguments, timeout=timeout, binary=binary)
        report["evidence"].append(record)
        return record, data

    inventory, _ = query([adb, "devices", "-l"])
    if inventory.get("exit_code") != 0:
        report.update(status="adb_error", error=inventory.get("error") or inventory.get("stderr") or "ADB inventory failed")
        return report
    report["devices"] = parse_devices(inventory["stdout"])
    try:
        selected = select_device(report["devices"], serial)
    except ValueError as exc:
        report.update(status="device_selection_required", error=str(exc))
        return report
    report["serial"] = selected
    prefix = [adb, "-s", selected]
    for key in PROPERTIES:
        record, _ = query(prefix + ["shell", "getprop", key])
        report["properties"][key] = record["stdout"].strip() if record.get("exit_code") == 0 else None
    for key, arguments in (
        ("release", ["shell", "uname", "-r"]),
        ("architecture", ["shell", "uname", "-m"]),
        ("page_size", ["shell", "getconf", "PAGESIZE"]),
        ("compiler_version", ["shell", "cat", "/proc/version"]),
        ("partition_links", ["shell", "ls", "-l", "/dev/block/by-name"]),
    ):
        record, _ = query(prefix + arguments)
        report["kernel"][key] = record["stdout"].strip() if record.get("exit_code") == 0 else None
    raw_page_size = report["kernel"].get("page_size")
    report["kernel"]["page_size"] = int(raw_page_size) if raw_page_size and raw_page_size.isdigit() else None
    report["kernel"].update(parse_kernel_identity(report["kernel"].get("release")))
    record, data = query(prefix + ["exec-out", "cat", "/proc/config.gz"], binary=True)
    if record.get("exit_code") == 0:
        try:
            report["config"] = parse_config(data)
            report["config_sha256"] = config_fingerprint(data)
        except (OSError, EOFError) as exc:
            report["config_error"] = str(exc)
    else:
        report["config_error"] = record.get("error") or record.get("stderr") or "Kernel config unavailable"
    if report["kernel"]["page_size"] is None:
        sizes = [size for key, size in (("CONFIG_ARM64_4K_PAGES", 4096),
                                      ("CONFIG_ARM64_16K_PAGES", 16384),
                                      ("CONFIG_ARM64_64K_PAGES", 65536)) if report["config"].get(key) == "y"]
        if len(sizes) == 1:
            report["kernel"]["page_size"] = sizes[0]
            report["kernel"]["page_size_source"] = "kernel_config"
    else:
        report["kernel"]["page_size_source"] = "getconf"
    failed = sum(item.get("exit_code") != 0 for item in report["evidence"])
    report.update(status="collected_with_gaps" if failed or report.get("config_error") else "collected",
                  failed_commands=failed)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default=shutil.which("adb") or "adb")
    parser.add_argument("--serial", help="Required when multiple ready devices are connected")
    parser.add_argument("--timeout", type=float, default=15, help="Per-command timeout in seconds")
    parser.add_argument("--out", type=Path, help="New output directory; existing reports are never overwritten")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    out = args.out or Path("android-kernel/output") / stamp
    destination = out / "profile.json"
    if destination.exists():
        parser.error(f"Report already exists: {destination}; choose a new --out directory")
    report = collect(args.adb, args.serial, args.timeout)
    report["collected_at_utc"] = stamp
    out.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"STATUS: {report['status']}")
    print(f"REPORT: {destination.resolve()}")
    if report.get("error"):
        print(f"ERROR: {report['error']}", file=sys.stderr)
        return 2
    print(f"MODEL: {report['properties'].get('ro.product.model') or 'UNKNOWN'}")
    print(f"KERNEL: {report['kernel'].get('release') or 'UNKNOWN'}")
    print(f"FAILED COMMANDS: {report['failed_commands']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
