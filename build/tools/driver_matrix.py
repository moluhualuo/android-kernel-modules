#!/usr/bin/env python3
"""Build, audit, package and select versioned Android kernel modules."""
import argparse
import datetime
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import uuid

from ko_audit import audit_module, config_fingerprint, parse_config, read_symvers, sha256


HERE = Path(__file__).resolve().parent
BUILD_ROOT = HERE.parent
SOURCE = BUILD_ROOT.parent / "src"
CATALOG = BUILD_ROOT / "research/targets.json"
MODULES = {"mstd": {"source": "mstd", "runtime_symbols": ["mm_access", "access_remote_vm", "module_mutex"]},
           "modhide": {"source": "modhide", "runtime_symbols": ["module_mutex"]}}
REQUIRED_CONFIG = ("CONFIG_ARM64", "CONFIG_MODULES", "CONFIG_MMU", "CONFIG_MODVERSIONS",
                   "CONFIG_KPROBES", "CONFIG_KALLSYMS", "CONFIG_KALLSYMS_ALL")
RELEASE_PATTERN = re.compile(r"^(\d+)\.(\d+)\.\d+-(android\d+)-(\d+)(?:-|$)")


def release_identity(release):
    match = RELEASE_PATTERN.match(release or "")
    if not match:
        return {"branch": None, "kernel_series": None, "kmi_generation": None}
    major, minor, android, generation = match.groups()
    series = f"{major}.{minor}"
    return {"branch": f"{android}-{series}", "kernel_series": series, "kmi_generation": int(generation)}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def target_config(target_id):
    catalog = read_json(CATALOG)
    for target in catalog["targets"]:
        if target["id"] == target_id:
            return catalog, target
    raise ValueError(f"Unknown target: {target_id}")


def page_size(config):
    sizes = [size for key, size in (("CONFIG_ARM64_4K_PAGES", 4096),
                                  ("CONFIG_ARM64_16K_PAGES", 16384),
                                  ("CONFIG_ARM64_64K_PAGES", 65536)) if config.get(key) == "y"]
    return sizes[0] if len(sizes) == 1 else None


def preflight(kernel_out, target_id, expected_release=None, llvm="1", check_compiler=False):
    _, target = target_config(target_id)
    root = Path(kernel_out).resolve()
    errors = []
    result = {"target": target, "kernel_out": str(root), "errors": errors}
    if not target["enabled"]:
        errors.append("Target is reserved; enable it only after branch-specific build and ABI review")
    required_files = ("Makefile", ".config", "Module.symvers", "System.map", "vmlinux",
                      "include/config/auto.conf", "include/generated/utsrelease.h")
    for name in required_files:
        if not (root / name).is_file():
            errors.append(f"Missing built kernel input: {name}; modules_prepare alone is insufficient")
    if errors:
        result["status"] = "failed"
        return result
    config = parse_config((root / ".config").read_text(encoding="utf-8"))
    compiled = parse_config((root / "include/config/auto.conf").read_text(encoding="utf-8"))
    if config_fingerprint(config) != config_fingerprint(compiled):
        errors.append(".config differs from generated auto.conf; rebuild the kernel with its matching toolchain")
        result["config_differences"] = {key: {"configured": config.get(key, "n"),
                                               "compiled": compiled.get(key, "n")}
                                        for key in sorted(config.keys() | compiled.keys())
                                        if config.get(key, "n") != compiled.get(key, "n")}
    for key in REQUIRED_CONFIG:
        if config.get(key) != "y":
            errors.append(f"{key}=y required by the current modules")
    if config.get("CONFIG_EXTENDED_MODVERSIONS") == "y":
        errors.append("Extended modversions are not supported by this release")
    header = (root / "include/generated/utsrelease.h").read_text(encoding="utf-8")
    match = re.search(r'^#define UTS_RELEASE "([^"]+)"', header, re.MULTILINE)
    release = match.group(1) if match else None
    identity = release_identity(release)
    if identity["branch"] != target["branch"]:
        errors.append(f"Generated release {release!r} does not identify target branch {target['branch']}")
    if expected_release and release != expected_release:
        errors.append("Requested device release differs from built kernel release; LOCALVERSION will not be rewritten")
    source_revision = None
    source_root = root / "source" if (root / "source").is_dir() else root
    if (source_root / ".git").exists():
        revision = subprocess.run(["git", "-C", str(source_root), "rev-parse", "HEAD"],
                                  capture_output=True, text=True, check=False)
        if revision.returncode == 0:
            source_revision = revision.stdout.strip()
    elif (source_root / "source-origin.json").is_file():
        origin = read_json(source_root / "source-origin.json")
        if origin.get("status") == "downloaded" and re.fullmatch(r"[0-9a-f]{12,40}", origin.get("kernel_revision", "")):
            source_revision = origin["kernel_revision"]
    release_revision = re.search(r"-g([0-9a-f]{7,40})(?:-|$)", release or "")
    if release_revision and source_revision and not source_revision.startswith(release_revision.group(1)):
        errors.append("Source git revision differs from the commit identified by the generated release")
    if page_size(config) != target["page_size"]:
        errors.append(f"Kernel page size does not match target {target['page_size']}")
    symbols = read_symvers(root / "Module.symvers")
    if "module_layout" not in symbols:
        errors.append("Missing module_layout in Module.symvers")
    original = root / "vmlinux.symvers"
    symvers_status = "original_vmlinux_symvers_unavailable"
    if original.is_file():
        if read_symvers(original) != symbols:
            errors.append("Module.symvers differs from vmlinux.symvers; patched CRC input is rejected")
            symvers_status = "mismatch"
        else:
            symvers_status = "matches_vmlinux_symvers"
    system_symbols = set()
    for line in (root / "System.map").read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if len(fields) >= 3:
            system_symbols.add(fields[2])
    for symbol in sorted({name for module in MODULES.values() for name in module["runtime_symbols"]}):
        if symbol not in system_symbols:
            errors.append(f"Runtime private dependency absent from System.map: {symbol}")
    if "kallsyms_lookup_name" not in system_symbols:
        errors.append("kallsyms_lookup_name absent from System.map")
    compiler = None
    if check_compiler:
        if llvm == "1":
            clang = "clang"
        elif llvm.endswith("/"):
            clang = llvm + "clang"
        elif re.fullmatch(r"-\d+", llvm):
            clang = "clang" + llvm
        else:
            raise ValueError("--llvm must be 1, an LLVM directory ending in '/', or a version suffix such as -17")
        run = subprocess.run([clang, "--version"], capture_output=True, text=True, check=False)
        compiler = run.stdout.splitlines()[0] if run.stdout else None
        expected_compiler = config.get("CONFIG_CC_VERSION_TEXT", "").strip('"')
        if run.returncode or not expected_compiler or compiler != expected_compiler:
            errors.append(f"Compiler differs from kernel config: found {compiler!r}, expected {expected_compiler!r}")
    result.update(status="failed" if errors else "passed", kernel={"release": release, **identity,
                  "architecture": target["architecture"], "page_size": page_size(config),
                  "config_sha256": config_fingerprint(config), "config": config,
                  "module_symvers_sha256": sha256(root / "Module.symvers"),
                  "module_layout_crc": symbols.get("module_layout", {}).get("crc"),
                  "source_revision": source_revision,
                  "vmlinux_sha256": sha256(root / "vmlinux"), "symvers_origin_check": symvers_status,
                  "compiler": compiler or config.get("CONFIG_CC_VERSION_TEXT", "").strip('"')})
    return result


def require_preflight(result):
    if result["status"] != "passed":
        raise ValueError("Kernel preflight failed:\n" + "\n".join(result["errors"]))


def build(args):
    if os.name == "nt":
        raise ValueError("Run build in WSL/Linux; preflight, audit, package and select also run on Windows")
    catalog, target = target_config(args.target)
    result = preflight(args.kernel_out, args.target, args.expected_release, args.llvm, check_compiler=True)
    require_preflight(result)
    if result["kernel"]["symvers_origin_check"] != "matches_vmlinux_symvers":
        raise ValueError("This release requires the original vmlinux.symvers to corroborate Module.symvers")
    root = Path(args.kernel_out).resolve()
    if (args.sign_key is None) != (args.sign_cert is None):
        raise ValueError("Supply --sign-key and --sign-cert together")
    if result["kernel"]["config"].get("CONFIG_MODULE_SIG_FORCE") == "y" and not args.sign_key:
        raise ValueError("Signature enforcement requires --sign-key and --sign-cert from the target's trusted key")
    if args.reference_module:
        args.reference_module = args.reference_module.resolve()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    build_id = f"{target['id']}-{stamp}-{uuid.uuid4().hex[:8]}"
    destination = Path(args.out).resolve() / build_id
    destination.mkdir(parents=True, exist_ok=False)
    work = destination / "work"
    dist = destination / "dist"
    work.mkdir()
    dist.mkdir()
    write_json(destination / "preflight.json", result)
    manifest = {"schema_version": 1, "build_id": build_id, "driver_version": catalog["driver_version"],
                "uapi_version": catalog["uapi_version"], "target": target, "kernel": result["kernel"],
                "compatibility": {"scope": "exact_kernel", "stable_kmi": False,
                                  "reason": "Current source resolves private kernel symbols at runtime"},
                "validation": {"build": "running", "artifact_audit": "not_run", "device_load": "not_run"},
                "artifacts": []}
    snapshots = {name: sha256(root / name) for name in (".config", "Module.symvers", "include/config/auto.conf", "include/generated/utsrelease.h")}
    try:
        for name, module in MODULES.items():
            stage = work / name
            stage.mkdir()
            source_files = []
            for source in sorted((SOURCE / module["source"]).iterdir()):
                if source.suffix in (".c", ".h") or source.name == "Kbuild":
                    shutil.copyfile(source, stage / source.name)
                    source_files.append({"path": f"{module['source']}/{source.name}", "sha256": sha256(source)})
            command = ["make", "-C", str(root), f"M={stage}", "ARCH=arm64", f"LLVM={args.llvm}",
                       f"-j{args.jobs}", "CONFIG_APPMEM_DEBUG=m", "modules"]
            print("Building", name, "in", stage, flush=True)
            with (destination / f"{name}-build.log").open("w", encoding="utf-8") as log:
                completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
            changed = [key for key, digest in snapshots.items() if sha256(root / key) != digest]
            if changed:
                raise ValueError("Kernel build inputs changed during module compilation: " + ", ".join(changed))
            if completed.returncode:
                raise ValueError(f"{name} compilation failed; see {destination / (name + '-build.log')}")
            built = stage / f"{name}.ko"
            if args.sign_key:
                subprocess.run([str(root / "scripts/sign-file"), "sha256", str(args.sign_key.resolve()),
                                str(args.sign_cert.resolve()), str(built)], check=True)
            audit = audit_module(built, root, args.kmi_list, args.reference_module)
            if audit["status"] != "passed":
                write_json(destination / f"{name}-audit-failed.json", audit)
                raise ValueError(f"{name} artifact audit failed: " + "; ".join(audit["errors"]))
            if audit["name"] != name:
                raise ValueError(f"Unexpected built module name: {audit['name']!r}")
            if name == "mstd" and audit["modinfo"].get("version") != [catalog["driver_version"]]:
                raise ValueError("Source MODULE_VERSION differs from targets.json driver_version")
            shutil.copyfile(built, dist / built.name)
            manifest["artifacts"].append({"path": built.name, "sha256": audit["sha256"], "audit": audit,
                                          "source_files": source_files, "runtime_private_symbols": module["runtime_symbols"]})
        manifest["validation"].update(build="passed", artifact_audit="passed")
        write_json(dist / "manifest.json", manifest)
        (dist / "SHA256SUMS").write_text("".join(f"{a['sha256']}  {a['path']}\n" for a in manifest["artifacts"])
                                            + f"{sha256(dist / 'manifest.json')}  manifest.json\n", encoding="utf-8")
        print(json.dumps({"status": "built_and_audited", "dist": str(dist), "device_load": "not_run"}, indent=2))
        return {"status": "built_and_audited", "dist": str(dist), "build_id": build_id}
    except Exception as exc:
        manifest["validation"]["build"] = "failed"
        manifest["error"] = str(exc)
        write_json(destination / "failed-build.json", manifest)
        raise


def artifact_path(directory, relative):
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts or "\\" in relative or ":" in relative:
        raise ValueError(f"Unsafe artifact path: {relative}")
    root = Path(directory).resolve()
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root) or candidate == root:
        raise ValueError(f"Artifact escapes package directory: {relative}")
    return candidate


def validate_distribution(directory):
    directory = Path(directory)
    manifest = read_json(directory / "manifest.json")
    if manifest.get("schema_version") != 1:
        raise ValueError("Unsupported manifest schema")
    validation = manifest.get("validation", {})
    if validation.get("build") != "passed" or validation.get("artifact_audit") != "passed":
        raise ValueError("Manifest does not describe a successfully audited build")
    artifacts = manifest.get("artifacts", [])
    if {item.get("path") for item in artifacts} != {"mstd.ko", "modhide.ko"} or len(artifacts) != 2:
        raise ValueError("Expected exactly mstd.ko and modhide.ko in the manifest")
    for item in artifacts:
        path = artifact_path(directory, item["path"])
        if sha256(path) != item["sha256"]:
            raise ValueError(f"Artifact hash mismatch: {item['path']}")
        if item.get("audit", {}).get("status") != "passed" or item["audit"].get("sha256") != item["sha256"]:
            raise ValueError(f"Missing successful artifact audit: {item['path']}")
    sums = {}
    for line in (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        if relative in sums:
            raise ValueError("Duplicate checksum entry")
        sums[relative] = digest
    expected = {item["path"]: item["sha256"] for item in artifacts}
    expected["manifest.json"] = sha256(directory / "manifest.json")
    if sums != expected:
        raise ValueError("SHA256SUMS does not match the complete manifest and artifact set")
    return manifest


def mismatch_reasons(manifest, profile):
    reasons = []
    kernel = profile.get("kernel", {})
    expected = manifest["kernel"]
    if manifest.get("compatibility", {}).get("scope") != "exact_kernel":
        reasons.append("Unsupported compatibility scope; current source requires exact_kernel")
    if profile.get("status") not in ("collected", "collected_with_gaps"):
        reasons.append("Device profile was not collected from a ready device")
    identity = release_identity(kernel.get("release"))
    facts = {"release": kernel.get("release"), **identity,
             "architecture": {"aarch64": "arm64", "arm64": "arm64"}.get(kernel.get("architecture")),
             "page_size": kernel.get("page_size"), "config_sha256": profile.get("config_sha256")}
    for key in ("release", "branch", "kmi_generation", "architecture", "page_size", "config_sha256"):
        if facts.get(key) is None or expected.get(key) is None:
            reasons.append(f"Required fact unavailable: {key}")
        elif facts[key] != expected[key]:
            reasons.append(f"Mismatch {key}: device={facts[key]!r}, module={expected[key]!r}")
    if expected.get("config", {}).get("CONFIG_MODULE_SIG_FORCE") == "y":
        reasons.append("Device enforces signatures; verify the certificate against the device's trusted keys first")
    return reasons


def select(args):
    profile = read_json(args.profile)
    root = args.packages.resolve()
    manifests = [root / "manifest.json"] if (root / "manifest.json").is_file() else sorted(root.rglob("manifest.json"))
    candidates, rejected = [], []
    for path in manifests:
        try:
            manifest = validate_distribution(path.parent)
            reasons = mismatch_reasons(manifest, profile)
            if reasons:
                rejected.append({"manifest": str(path), "reasons": reasons})
            else:
                candidates.append({"manifest": str(path), "driver_version": manifest["driver_version"],
                                   "target": manifest["target"]["id"], "device_load": manifest["validation"].get("device_load", "not_run")})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            rejected.append({"manifest": str(path), "reasons": [str(exc)]})
    status = "candidate_requires_device_test" if len(candidates) == 1 else "ambiguous" if candidates else "no_match"
    print(json.dumps({"status": status, "candidates": candidates, "rejected": rejected,
                      "android_os_version": profile.get("properties", {}).get("ro.build.version.release"),
                      "note": "OS version is informational; selection uses the actual kernel. No device changes performed."}, ensure_ascii=False, indent=2))
    return 0 if len(candidates) == 1 else 2


def package(args):
    dist = args.build.resolve()
    manifest = validate_distribution(dist)
    if args.out.resolve().is_relative_to(dist):
        raise ValueError("Archive destination must be outside the distribution directory")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as stream:
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            for name in ["manifest.json", "SHA256SUMS"] + [item["path"] for item in manifest["artifacts"]]:
                archive.add(artifact_path(dist, name), arcname=name, recursive=False)
    print(json.dumps({"archive": str(args.out.resolve()), "sha256": sha256(args.out)}, indent=2))


def batch(args):
    specification = read_json(args.inputs)
    entries = specification.get("builds", [])
    if specification.get("schema_version") != 1 or not isinstance(entries, list) or not entries:
        raise ValueError("Inputs must contain schema_version=1 and a nonempty builds array")
    permitted = {"target", "kernel_out", "llvm", "expected_release", "kmi_list",
                 "reference_module", "sign_key", "sign_cert"}
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) - permitted:
            raise ValueError("Unknown build input fields")
        if not entry.get("kernel_out") or not entry.get("target"):
            raise ValueError("Every build requires target and kernel_out")
        target_config(entry["target"])
        if entry["target"] in seen:
            raise ValueError("Duplicate target in inputs: " + entry["target"])
        seen.add(entry["target"])
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    destination = args.out.resolve() / ("matrix-" + stamp)
    destination.mkdir(parents=True, exist_ok=False)
    summary = {"schema_version": 1, "operation": "preflight" if args.preflight_only else "build",
               "status": "running", "targets": []}
    for entry in entries:
        options = {"target": entry["target"], "llvm": entry.get("llvm", "1"),
                   "expected_release": entry.get("expected_release"), "jobs": args.jobs,
                   "out": args.out.resolve()}
        for key in ("kernel_out", "kmi_list", "reference_module", "sign_key", "sign_cert"):
            value = entry.get(key)
            path = Path(value) if value else None
            if path and not path.is_absolute():
                path = args.inputs.resolve().parent / path
            options[key] = path
        record = {"target": entry["target"], "status": "failed"}
        print("Processing", entry["target"], flush=True)
        try:
            report = preflight(options["kernel_out"], options["target"], options["expected_release"],
                               options["llvm"], check_compiler=True)
            write_json(destination / (entry["target"] + "-preflight.json"), report)
            require_preflight(report)
            if args.preflight_only:
                record.update(status="preflight_passed", device_load="not_run")
            else:
                record.update(build(argparse.Namespace(**options)))
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            record["error"] = str(exc)
        summary["targets"].append(record)
        write_json(destination / "matrix.json", summary)
    summary["status"] = "passed" if all(item["status"] != "failed" for item in summary["targets"]) else "failed"
    write_json(destination / "matrix.json", summary)
    print(json.dumps({"status": summary["status"], "report": str(destination / "matrix.json")}, indent=2))
    return int(summary["status"] != "passed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    sub = commands.add_parser("batch")
    sub.add_argument("--inputs", type=Path, required=True, help="JSON with schema_version and builds array")
    sub.add_argument("--out", type=Path, default=BUILD_ROOT / "out/driver-builds")
    sub.add_argument("--jobs", type=int, default=8)
    sub.add_argument("--preflight-only", action="store_true")
    for name in ("preflight", "build"):
        sub = commands.add_parser(name)
        sub.add_argument("--target", default="android14-6.1-arm64-4k")
        sub.add_argument("--kernel-out", required=True, type=Path)
        sub.add_argument("--expected-release")
        sub.add_argument("--llvm", default="1")
        if name == "preflight":
            sub.add_argument("--check-compiler", action="store_true")
            sub.add_argument("--report", type=Path, help="Write the complete preflight evidence as JSON")
        else:
            sub.add_argument("--out", type=Path, default=BUILD_ROOT / "out/driver-builds")
            sub.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
            sub.add_argument("--kmi-list", type=Path)
            sub.add_argument("--reference-module", type=Path)
            sub.add_argument("--sign-key", type=Path)
            sub.add_argument("--sign-cert", type=Path)
    sub = commands.add_parser("select")
    sub.add_argument("--profile", required=True, type=Path)
    sub.add_argument("--packages", required=True, type=Path)
    sub = commands.add_parser("package")
    sub.add_argument("--build", required=True, type=Path, help="Audited dist directory containing manifest.json")
    sub.add_argument("--out", required=True, type=Path, help="New .tar.gz archive; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            print(json.dumps(read_json(CATALOG), indent=2))
        elif args.command == "preflight":
            result = preflight(args.kernel_out, args.target, args.expected_release, args.llvm, args.check_compiler)
            if args.report:
                args.report.parent.mkdir(parents=True, exist_ok=True)
                write_json(args.report, result)
            summary = {**result, "kernel": {key: value for key, value in result.get("kernel", {}).items() if key != "config"}}
            print(json.dumps(summary, indent=2))
            return int(result["status"] != "passed")
        elif args.command == "build":
            if args.jobs < 1:
                raise ValueError("--jobs must be positive")
            build(args)
        elif args.command == "batch":
            if args.jobs < 1:
                raise ValueError("--jobs must be positive")
            return batch(args)
        elif args.command == "select":
            return select(args)
        elif args.command == "package":
            package(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
