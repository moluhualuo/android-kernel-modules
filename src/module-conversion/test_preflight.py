#!/usr/bin/env python3
"""Synthetic fixtures exercise the preflight parser, not a real kernel."""
import importlib.util
from pathlib import Path
import sys
import unittest

ARTIFACTS = Path(__file__).resolve().parent
MODULE = ARTIFACTS.parent / "appmem-module" / "check_module_env.py"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("check_module_env", MODULE)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.root = ARTIFACTS / "fixtures" / self._testMethodName
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "Makefile").write_text("# synthetic kernel build fixture\n", encoding="utf-8")
        self.config = self.root / ".config"
        self.config.write_text("CONFIG_MODULES=y\nCONFIG_MMU=y\nCONFIG_ARM64=y\n", encoding="utf-8")
        self.symvers = self.root / "Module.symvers"
        self.symvers.write_text("0x00000000\tmm_access\tvmlinux\tEXPORT_SYMBOL_GPL\n"
                                "0x00000000\taccess_remote_vm\tvmlinux\tEXPORT_SYMBOL_GPL\n", encoding="utf-8")

    def errors(self, kmi=None):
        return checker.check_kernel(self.root, kmi)[0]

    def test_valid_synthetic_exports(self):
        self.assertEqual(self.errors(), [])

    def test_no_modules(self):
        self.config.write_text("CONFIG_MMU=y\n", encoding="utf-8")
        self.assertTrue(any("CONFIG_MODULES" in e for e in self.errors()))

    def test_no_mmu(self):
        self.config.write_text("CONFIG_MODULES=y\n", encoding="utf-8")
        self.assertTrue(any("CONFIG_MMU" in e for e in self.errors()))

    def test_missing_config(self):
        self.config.unlink()
        self.assertTrue(any("Missing .config" in e for e in self.errors()))

    def test_missing_symvers(self):
        self.symvers.unlink()
        self.assertTrue(any("Missing Module.symvers" in e for e in self.errors()))

    def test_unexported_mm_access(self):
        self.symvers.write_text("0x0 access_remote_vm vmlinux EXPORT_SYMBOL\n", encoding="utf-8")
        self.assertTrue(any("mm_access" in e for e in self.errors()))

    def test_unexported_remote_vm(self):
        self.symvers.write_text("0x0 mm_access vmlinux EXPORT_SYMBOL\n", encoding="utf-8")
        self.assertTrue(any("access_remote_vm" in e for e in self.errors()))

    def test_namespaced_export_requires_review(self):
        self.symvers.write_text("0x0 mm_access vmlinux EXPORT_SYMBOL_GPL DEBUG_NS\n"
                                "0x0 access_remote_vm vmlinux EXPORT_SYMBOL\n", encoding="utf-8")
        self.assertTrue(any("namespace" in e for e in self.errors()))

    def test_non_vmlinux_dependency_requires_review(self):
        self.symvers.write_text("0x0 mm_access another_module EXPORT_SYMBOL_GPL\n"
                                "0x0 access_remote_vm vmlinux EXPORT_SYMBOL\n", encoding="utf-8")
        self.assertTrue(any("dependency needs review" in e for e in self.errors()))

    def test_kmi_allowlist(self):
        kmi = self.root / "abi_symbol_list"
        kmi.write_text("[abi_symbol_list]\n mm_access\n access_remote_vm # fixture\n", encoding="utf-8")
        self.assertEqual(self.errors(kmi), [])

    def test_kmi_missing_symbol(self):
        kmi = self.root / "abi_symbol_list"
        kmi.write_text("[abi_symbol_list]\n access_remote_vm\n", encoding="utf-8")
        self.assertTrue(any("KMI list: mm_access" in e for e in self.errors(kmi)))

    def test_missing_kmi_file(self):
        self.assertTrue(any("Missing KMI" in e for e in self.errors(self.root / "absent-kmi")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
