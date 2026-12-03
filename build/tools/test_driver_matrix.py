"""Synthetic ABI fixtures test rejection and packaging, not real-device support."""
import argparse
import contextlib
import copy
import gzip
import io
import json
from pathlib import Path
import struct
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import driver_matrix as matrix
import ko_audit as audit

sys.path.insert(0, str(matrix.SOURCE))
import collect_profile


RELEASE = "6.1.138-android14-11-gfixture"
VERMAGIC = RELEASE + " SMP preempt mod_unload modversions aarch64"
CRCS = {"module_layout": 0x11, "__fixture_import": 0x22, "capable": 0x33}
CONFIG = "".join(key + "=y\n" for key in matrix.REQUIRED_CONFIG) + "CONFIG_ARM64_4K_PAGES=y\nCONFIG_CC_VERSION_TEXT=\"fixture clang\"\n"


def elf_module(path, crcs=None, module_size=1088, machine=183, imports=None):
    crcs = CRCS if crcs is None else crcs
    imports = ["__fixture_import", "capable"] if imports is None else imports
    strtab = bytearray(b"\0")
    symtab = bytearray(24)
    for name in imports:
        offset = len(strtab)
        strtab.extend(name.encode() + b"\0")
        symtab.extend(struct.pack("<IBBHQQ", offset, 0x10, 0, 0, 0, 0))
    versions = b"".join(struct.pack("<Q", crc) + name.encode().ljust(56, b"\0") for name, crc in crcs.items())
    sections = [("", b"", 0, 0, 0),
                (".shstrtab", b"", 3, 0, 0),
                (".strtab", bytes(strtab), 3, 0, 0),
                (".symtab", bytes(symtab), 2, 2, 24),
                (".modinfo", f"vermagic={VERMAGIC}\0name={path.stem}\0version=2.2.0\0".encode(), 1, 0, 0),
                ("__versions", versions, 1, 0, 0),
                (".gnu.linkonce.this_module", b"\0" * module_size, 1, 0, 0)]
    names = bytearray(b"\0")
    name_offsets = [0]
    for name, *_ in sections[1:]:
        name_offsets.append(len(names))
        names.extend(name.encode() + b"\0")
    sections[1] = (".shstrtab", bytes(names), 3, 0, 0)
    blob = bytearray(64)
    headers = []
    for name_offset, (_, data, kind, link, entsize) in zip(name_offsets, sections):
        offset = len(blob)
        blob.extend(data)
        headers.append(struct.pack("<IIQQQQIIQQ", name_offset, kind, 0, 0, offset, len(data), link, 0, 1, entsize))
    shoff = len(blob)
    blob.extend(b"".join(headers))
    blob[:16] = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    struct.pack_into("<HHIQQQIHHHHHH", blob, 16, 1, machine, 1, 0, 0, shoff, 0, 64, 0, 0, 64, len(headers), 1)
    path.write_bytes(blob)


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.kernel = self.root / "kernel"
        self.kernel.mkdir()
        for name, value in {"Makefile": "# synthetic kernel\n", ".config": CONFIG,
                            "include/config/auto.conf": CONFIG,
                            "include/generated/utsrelease.h": f'#define UTS_RELEASE "{RELEASE}"\n',
                            "vmlinux": "synthetic fixture, never compiled or loaded",
                            "System.map": "\n".join("0 T " + symbol for symbol in ("kallsyms_lookup_name", "mm_access", "access_remote_vm", "module_mutex"))}.items():
            path = self.kernel / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value, encoding="utf-8")
        text = "".join(f"0x{crc:08x}\t{name}\tvmlinux\tEXPORT_SYMBOL_GPL\t\n" for name, crc in CRCS.items())
        (self.kernel / "Module.symvers").write_text(text, encoding="utf-8")
        (self.kernel / "vmlinux.symvers").write_text(text, encoding="utf-8")
        self.module = self.root / "mstd.ko"
        elf_module(self.module)

    def preflight(self):
        return matrix.preflight(self.kernel, "android14-6.1-arm64-4k")

    def module_audit(self, **kwargs):
        return audit.audit_module(self.module, self.kernel, **kwargs)

    def distribution(self, folder="dist"):
        dist = self.root / folder
        dist.mkdir()
        artifacts = []
        for name in ("mstd", "modhide"):
            path = dist / f"{name}.ko"
            elf_module(path)
            result = audit.audit_module(path, self.kernel)
            artifacts.append({"path": path.name, "sha256": result["sha256"], "audit": result})
        manifest = {"schema_version": 1, "build_id": folder, "driver_version": "2.2.0", "uapi_version": 2,
                    "target": {"id": "android14-6.1-arm64-4k"}, "kernel": self.preflight()["kernel"],
                    "compatibility": {"scope": "exact_kernel", "stable_kmi": False},
                    "validation": {"build": "passed", "artifact_audit": "passed", "device_load": "not_run"}, "artifacts": artifacts}
        matrix.write_json(dist / "manifest.json", manifest)
        self.update_checksums(dist)
        return dist, manifest

    def update_checksums(self, dist):
        (dist / "SHA256SUMS").write_text("".join(f"{audit.sha256(dist / name)}  {name}\n" for name in ("mstd.ko", "modhide.ko", "manifest.json")), encoding="utf-8")

    def profile(self):
        return {"status": "collected", "kernel": {"release": RELEASE, "architecture": "aarch64", "page_size": 4096},
                "properties": {"ro.build.version.release": "15"},
                "config_sha256": audit.config_fingerprint(audit.parse_config(CONFIG))}

    def test_generated_config_disagreement_blocks(self):
        (self.kernel / "include/config/auto.conf").write_text(CONFIG + "CONFIG_DEBUG_INFO_BTF_MODULES=y\n")
        self.assertTrue(any("differs from generated" in error for error in self.preflight()["errors"]))

    def test_config_disagreement_reports_affected_options(self):
        (self.kernel / "include/config/auto.conf").write_text(CONFIG + "CONFIG_DEBUG_INFO_BTF_MODULES=y\n")
        self.assertEqual(self.preflight()["config_differences"]["CONFIG_DEBUG_INFO_BTF_MODULES"],
                         {"configured": "n", "compiled": "y"})

    def test_source_revision_must_match_release_commit(self):
        (self.kernel / "source-origin.json").write_text(json.dumps({"status": "downloaded", "kernel_revision": "a" * 40}))
        (self.kernel / "include/generated/utsrelease.h").write_text('#define UTS_RELEASE "6.1.138-android14-11-gbbbbbbbbbbbb"\n')
        self.assertTrue(any("Source git revision differs" in error for error in self.preflight()["errors"]))

    def test_batch_keeps_results_after_a_target_fails(self):
        inputs = self.root / "inputs.json"
        matrix.write_json(inputs, {"schema_version": 1, "builds": [
            {"target": "android15-6.6-arm64-4k", "kernel_out": "kernel"},
            {"target": "android14-6.1-arm64-4k", "kernel_out": "kernel"}]})
        args = argparse.Namespace(inputs=inputs, out=self.root / "builds", jobs=1, preflight_only=True)
        with patch.object(matrix.subprocess, "run", return_value=argparse.Namespace(stdout="fixture clang\n", returncode=0)), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(matrix.batch(args), 1)
        report = matrix.read_json(next(args.out.glob("matrix-*/matrix.json")))
        self.assertEqual([item["status"] for item in report["targets"]], ["failed", "preflight_passed"])

    def test_batch_rejects_duplicate_targets_before_creating_output(self):
        inputs = self.root / "inputs.json"
        entry = {"target": "android14-6.1-arm64-4k", "kernel_out": "kernel"}
        matrix.write_json(inputs, {"schema_version": 1, "builds": [entry, entry]})
        args = argparse.Namespace(inputs=inputs, out=self.root / "builds", jobs=1, preflight_only=True)
        with self.assertRaisesRegex(ValueError, "Duplicate target"):
            matrix.batch(args)
        self.assertFalse(args.out.exists())

    def test_crc_replacement_blocks_before_any_build(self):
        (self.kernel / "Module.symvers").write_text("0x99999999 module_layout vmlinux EXPORT_SYMBOL\n")
        self.assertTrue(any("patched CRC input" in error for error in self.preflight()["errors"]))

    def test_missing_private_dependency_blocks(self):
        (self.kernel / "System.map").write_text("0 T kallsyms_lookup_name\n")
        self.assertTrue(any("mm_access" in error for error in self.preflight()["errors"]))

    def test_requested_release_is_checked_without_rewriting(self):
        before = (self.kernel / ".config").read_bytes()
        result = matrix.preflight(self.kernel, "android14-6.1-arm64-4k", "6.1.166-dirty")
        self.assertTrue(any("LOCALVERSION" in error for error in result["errors"]))
        self.assertEqual((self.kernel / ".config").read_bytes(), before)

    def test_compiler_mismatch_blocks(self):
        with patch.object(matrix.subprocess, "run", return_value=argparse.Namespace(stdout="different clang\n", returncode=0)):
            result = matrix.preflight(self.kernel, "android14-6.1-arm64-4k", check_compiler=True)
        self.assertTrue(any("Compiler differs" in error for error in result["errors"]))

    def test_reserved_branches_do_not_claim_support(self):
        result = matrix.preflight(self.kernel, "android15-6.6-arm64-4k")
        self.assertEqual(result["status"], "failed")

    def test_no_android_branch_guess_from_bare_kernel_release(self):
        self.assertIsNone(matrix.release_identity("6.1.166-dirty")["branch"])
        self.assertEqual(matrix.release_identity(RELEASE)["kmi_generation"], 11)

    def test_synthetic_valid_crc_imports_pass(self):
        self.assertEqual(self.module_audit()["errors"], [])

    def test_double_underscore_import_is_not_skipped(self):
        (self.kernel / "Module.symvers").write_text("0x11 module_layout vmlinux EXPORT_SYMBOL\n0x33 capable vmlinux EXPORT_SYMBOL\n")
        self.assertTrue(any("__fixture_import" in error for error in self.module_audit()["errors"]))

    def test_every_crc_is_compared(self):
        elf_module(self.module, crcs={**CRCS, "__fixture_import": 0x99})
        self.assertIn("CRC missing or mismatched: __fixture_import", self.module_audit()["errors"])

    def test_empty_version_records_fail(self):
        elf_module(self.module, crcs={})
        self.assertTrue(any("module_layout" in error for error in self.module_audit()["errors"]))

    def test_kmi_list_checks_compiler_imports_too(self):
        kmi = self.root / "kmi"
        kmi.write_text("[abi_symbol_list]\n module_layout\n capable\n")
        self.assertIn("Symbol absent from supplied KMI list: __fixture_import", self.module_audit(kmi_list=kmi)["errors"])

    def test_reference_layout_size_is_not_hardcoded(self):
        reference = self.root / "reference.ko"
        elf_module(reference, module_size=1024)
        self.assertIn("Reference module this_module size differs", self.module_audit(reference=reference)["errors"])
        elf_module(self.module, module_size=1024)
        self.assertEqual(self.module_audit(reference=reference)["errors"], [])

    def test_external_provider_and_missing_namespace_fail(self):
        (self.kernel / "Module.symvers").write_text("0x11 module_layout vmlinux EXPORT_SYMBOL\n0x22 __fixture_import external EXPORT_SYMBOL NS\n0x33 capable vmlinux EXPORT_SYMBOL\n")
        errors = self.module_audit()["errors"]
        self.assertTrue(any("External module dependency" in error for error in errors))
        self.assertTrue(any("namespace" in error for error in errors))

    def test_wrong_architecture_and_truncated_elf_fail(self):
        elf_module(self.module, machine=62)
        with self.assertRaises(ValueError):
            audit.inspect_elf(self.module)
        self.module.write_bytes(b"\x7fELF")
        with self.assertRaises(ValueError):
            audit.inspect_elf(self.module)

    def test_android_15_os_can_select_android14_kernel(self):
        _, manifest = self.distribution()
        self.assertEqual(matrix.mismatch_reasons(manifest, self.profile()), [])

    def test_page_size_kmi_generation_and_config_changes_fail(self):
        _, manifest = self.distribution()
        for update in ({"page_size": 16384}, {"release": RELEASE.replace("android14-11", "android14-12")}, {"architecture": "x86_64"}):
            profile = self.profile()
            profile["kernel"].update(update)
            self.assertTrue(matrix.mismatch_reasons(manifest, profile))
        profile = self.profile()
        profile["config_sha256"] = "different"
        self.assertTrue(matrix.mismatch_reasons(manifest, profile))

    def test_old_incomplete_profile_is_rejected(self):
        _, manifest = self.distribution()
        profile = self.profile()
        del profile["config_sha256"]
        self.assertIn("Required fact unavailable: config_sha256", matrix.mismatch_reasons(manifest, profile))
        profile = self.profile()
        profile["status"] = "device_selection_required"
        self.assertTrue(matrix.mismatch_reasons(manifest, profile))

    def test_signature_enforcement_needs_device_trust_verification(self):
        _, manifest = self.distribution()
        manifest["kernel"]["config"]["CONFIG_MODULE_SIG_FORCE"] = "y"
        self.assertTrue(any("trusted keys" in reason for reason in matrix.mismatch_reasons(manifest, self.profile())))

    def test_tampering_with_either_artifact_or_manifest_is_rejected(self):
        dist, _ = self.distribution()
        (dist / "mstd.ko").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            matrix.validate_distribution(dist)
        dist, manifest = self.distribution("other")
        manifest["driver_version"] = "tampered"
        matrix.write_json(dist / "manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
            matrix.validate_distribution(dist)

    def test_archive_contains_only_manifest_artifacts_and_checksums(self):
        dist, _ = self.distribution()
        (dist / "obsolete-univ.ko").write_bytes(b"stale")
        archive = self.root / "package.tar.gz"
        with contextlib.redirect_stdout(io.StringIO()):
            matrix.package(argparse.Namespace(build=dist, out=archive))
        with tarfile.open(archive) as handle:
            self.assertEqual(set(handle.getnames()), {"mstd.ko", "modhide.ko", "manifest.json", "SHA256SUMS"})
        with self.assertRaises(FileExistsError):
            matrix.package(argparse.Namespace(build=dist, out=archive))

    def test_unsafe_paths_fail(self):
        for path in ("../escape.ko", "/absolute.ko", "C:/escape.ko", "..\\escape.ko"):
            with self.assertRaises(ValueError):
                matrix.artifact_path(self.root, path)

    def test_multiple_candidates_are_not_automatically_chosen(self):
        self.distribution("one")
        self.distribution("two")
        profile = self.root / "profile.json"
        matrix.write_json(profile, self.profile())
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = matrix.select(argparse.Namespace(profile=profile, packages=self.root))
        self.assertEqual(result, 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "ambiguous")

    def test_collector_and_builder_config_hashes_agree(self):
        text = CONFIG + "# CONFIG_UNUSED_FIXTURE is not set\n"
        self.assertEqual(collect_profile.config_fingerprint(gzip.compress(text.encode())),
                         audit.config_fingerprint(audit.parse_config(text)))


if __name__ == "__main__":
    unittest.main()
