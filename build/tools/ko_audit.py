#!/usr/bin/env python3
"""Read-only ELF/module audit. No CRC rewriting and no skipped '__' imports."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_config(text):
    result = {}
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            result[key] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            result[line[2:-11]] = "n"
    return result


def config_fingerprint(values):
    # Missing and explicitly disabled options are equivalent in generated configs.
    enabled = {key: value for key, value in values.items() if value != "n"}
    return hashlib.sha256(json.dumps(enabled, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read_symvers(path):
    symbols = {}
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split()
        if not fields:
            continue
        if len(fields) not in (4, 5):
            raise ValueError(f"Invalid Module.symvers line {number}")
        value = int(fields[0], 16)
        if value < 0 or value > 0xffffffff or fields[1] in symbols:
            raise ValueError(f"Invalid or duplicate symbol on Module.symvers line {number}")
        symbols[fields[1]] = {"crc": value, "provider": fields[2],
                              "export": fields[3], "namespace": fields[4] if len(fields) == 5 else ""}
    if not symbols:
        raise ValueError("Module.symvers is empty")
    return symbols


def read_kmi(path):
    symbols = set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        token = line.split("#", 1)[0].strip()
        if token and not token.startswith("["):
            symbols.update(token.split())
    if not symbols:
        raise ValueError("KMI list is empty")
    return symbols


def inspect_elf(path):
    blob = Path(path).read_bytes()

    def part(offset, size):
        if offset < 0 or size < 0 or offset + size > len(blob):
            raise ValueError("Truncated ELF")
        return blob[offset:offset + size]

    def cstring(data, offset):
        if not 0 <= offset < len(data):
            raise ValueError("Invalid ELF string offset")
        end = data.find(b"\0", offset)
        if end < 0:
            raise ValueError("Unterminated ELF string")
        return data[offset:end].decode("utf-8", errors="strict")

    if part(0, 7) != b"\x7fELF\x02\x01\x01":
        raise ValueError("Expected ELF64 little-endian module")
    header = struct.unpack("<HHIQQQIHHHHHH", part(16, 48))
    kind, machine = header[:2]
    shoff, shentsize, shnum, shstrndx = header[5], header[10], header[11], header[12]
    if kind != 1 or machine != 183:
        raise ValueError("Expected relocatable AArch64 ELF module")
    if shentsize != 64 or not shnum or shstrndx >= shnum:
        raise ValueError("Unsupported ELF section table")
    sections = [struct.unpack("<IIQQQQIIQQ", part(shoff + i * 64, 64)) for i in range(shnum)]
    strings_header = sections[shstrndx]
    names = part(strings_header[4], strings_header[5])
    named = {}
    for section in sections:
        name = cstring(names, section[0])
        if name in named:
            raise ValueError(f"Duplicate ELF section: {name}")
        named[name] = section

    def section_data(name):
        section = named.get(name)
        return part(section[4], section[5]) if section else b""

    if any(name.startswith("__version_ext_") for name in named):
        raise ValueError("Extended modversions need a target-specific parser; unsupported in this release")
    info = {}
    for entry in section_data(".modinfo").split(b"\0"):
        if b"=" in entry:
            key, value = entry.decode("utf-8").split("=", 1)
            info.setdefault(key, []).append(value)
    versions = {}
    records = section_data("__versions")
    if len(records) % 64:
        raise ValueError("Invalid __versions record size")
    for offset in range(0, len(records), 64):
        crc = struct.unpack_from("<Q", records, offset)[0]
        name = cstring(records[offset + 8:offset + 64], 0)
        if not name or name in versions or crc > 0xffffffff:
            raise ValueError("Invalid or duplicate modversion record")
        versions[name] = crc
    imports = set()
    weak_imports = set()
    if ".symtab" not in named:
        raise ValueError("Missing symbol table; audit before stripping the module")
    for section in sections:
        if section[1] != 2:  # SHT_SYMTAB
            continue
        if section[9] != 24 or section[5] % 24 or section[6] >= shnum:
            raise ValueError("Invalid ELF symbol table")
        symbols = part(section[4], section[5])
        strings_header = sections[section[6]]
        strings = part(strings_header[4], strings_header[5])
        for offset in range(0, len(symbols), 24):
            name_offset, symbol_info, _, index, _, _ = struct.unpack_from("<IBBHQQ", symbols, offset)
            if index == 0 and name_offset:
                name = cstring(strings, name_offset)
                (weak_imports if symbol_info >> 4 == 2 else imports).add(name)
    vermagic = info.get("vermagic", [])
    if len(vermagic) != 1 or not vermagic[0].strip():
        raise ValueError("Expected exactly one nonempty vermagic")
    module_size = named.get(".gnu.linkonce.this_module", (0,) * 10)[5]
    if not module_size:
        raise ValueError("Missing this_module structure")
    return {"sha256": sha256(path), "vermagic": vermagic[0].strip(),
            "name": info.get("name", [None])[0], "modinfo": info,
            "this_module_size": module_size, "versions": versions,
            "imports": sorted(imports), "weak_imports": sorted(weak_imports),
            "signature_present": blob.endswith(b"~Module signature appended~\n")}


def audit_module(path, kernel_out, kmi_list=None, reference=None):
    root = Path(kernel_out)
    config = parse_config((root / ".config").read_text(encoding="utf-8"))
    symbols = read_symvers(root / "Module.symvers")
    result = inspect_elf(path)
    errors = []
    allowed = read_kmi(kmi_list) if kmi_list else None
    namespaces = set(result["modinfo"].get("import_ns", []))
    release_header = (root / "include/generated/utsrelease.h").read_text(encoding="utf-8")
    expected_release = release_header.split('"')[1]
    if result["vermagic"].split()[0] != expected_release:
        errors.append("vermagic release differs from generated kernel release")
    if "aarch64" not in result["vermagic"].split():
        errors.append("vermagic architecture is not aarch64")
    if config.get("CONFIG_MODVERSIONS") != "y":
        errors.append("CONFIG_MODVERSIONS=y required for the versioned workflow")
    if not result["versions"] or "module_layout" not in result["versions"]:
        errors.append("Missing modversion records / module_layout CRC")
    required = set(result["imports"]) | set(result["versions"])
    # Optional weak imports may be absent; exported weak imports still require an audit.
    required.update(name for name in result["weak_imports"] if name in symbols)
    for name in sorted(required):
        export = symbols.get(name)
        if export is None:
            errors.append(f"Unexported import/version: {name}")
            continue
        if export["provider"] != "vmlinux":
            errors.append(f"External module dependency requires packaging: {name} ({export['provider']})")
        if export["namespace"] and export["namespace"] not in namespaces:
            errors.append(f"Missing import namespace: {name} ({export['namespace']})")
        if result["versions"].get(name) != export["crc"]:
            errors.append(f"CRC missing or mismatched: {name}")
        if allowed is not None and name not in allowed:
            errors.append(f"Symbol absent from supplied KMI list: {name}")
    result["kmi_import_audit"] = "passed" if allowed is not None else "not_checked"
    result["reference_audit"] = "not_checked"
    if reference:
        ref = inspect_elf(reference)
        if ref["vermagic"] != result["vermagic"]:
            errors.append("Reference module vermagic differs")
        if ref["this_module_size"] != result["this_module_size"]:
            errors.append("Reference module this_module size differs")
        for name in sorted(result["versions"].keys() & ref["versions"].keys()):
            if result["versions"][name] != ref["versions"][name]:
                errors.append(f"Reference module CRC differs: {name}")
        if "module_layout" not in ref["versions"]:
            errors.append("Reference module lacks module_layout CRC")
        result["reference_audit"] = {"sha256": ref["sha256"], "status": "compared"}
    result.update(errors=errors, status="failed" if errors else "passed")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel-out", required=True, type=Path)
    parser.add_argument("--kmi-list", type=Path)
    parser.add_argument("--reference-module", type=Path)
    parser.add_argument("modules", nargs="+", type=Path)
    args = parser.parse_args(argv)
    failed = False
    for path in args.modules:
        try:
            result = audit_module(path, args.kernel_out, args.kmi_list, args.reference_module)
        except (OSError, ValueError, IndexError, struct.error, UnicodeError) as exc:
            result = {"status": "failed", "errors": [str(exc)]}
        print(json.dumps({"module": str(path), **result}, indent=2))
        failed |= result["status"] != "passed"
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
