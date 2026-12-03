import gzip
import unittest

import collect_profile as profile


class ProfileTests(unittest.TestCase):
    def test_select_ready_device(self):
        devices = profile.parse_devices("List of devices attached\nTEST_A device product:fixture\nTEST_B unauthorized\n")
        self.assertEqual(profile.select_device(devices), "TEST_A")

    def test_no_or_multiple_devices_do_not_guess(self):
        for devices in ({}, {"A": "unauthorized"}, {"A": "device", "B": "device"}):
            with self.assertRaises(ValueError):
                profile.select_device(devices)
        self.assertEqual(profile.select_device({"A": "device", "B": "device"}, "B"), "B")

    def test_parse_config(self):
        data = gzip.compress(b"CONFIG_MODULES=y\n# CONFIG_MODULE_SIG_FORCE is not set\nCONFIG_ARM64=y\n")
        self.assertEqual(profile.parse_config(data), {"CONFIG_MODULES": "y", "CONFIG_MODULE_SIG_FORCE": "n", "CONFIG_ARM64": "y"})

    def test_fixture_collection_only_uses_read_commands(self):
        commands = []

        def runner(command, **kwargs):
            commands.append(command)
            data = b""
            rc = 0
            if command[-2:] == ["devices", "-l"]:
                data = b"List of devices attached\nTEST_DEVICE device\n"
            elif command[-1] == "ro.product.model":
                data = b"TEST_MODEL\n"
            elif command[-2:] == ["uname", "-r"]:
                data = b"5.10.0-test-fixture\n"
            elif command[-1] == "/proc/config.gz":
                data = gzip.compress(b"CONFIG_MODULES=y\n")
            elif command[-1] == "/dev/block/by-name":
                rc = 1
            record = {"command": command, "executed": True, "exit_code": rc, "stderr": "permission denied" if rc else ""}
            if not kwargs.get("binary"):
                record["stdout"] = data.decode()
            return record, data

        result = profile.collect("adb", runner=runner)
        self.assertEqual(result["status"], "collected_with_gaps")
        self.assertEqual(result["properties"]["ro.product.model"], "TEST_MODEL")
        self.assertEqual(result["config"], {"CONFIG_MODULES": "y"})
        self.assertEqual(result["failed_commands"], 1)
        for command in commands:
            self.assertFalse(set(command) & {"reboot", "flash", "erase", "root", "unlock", "push", "su"})

    def test_adb_failure_keeps_exact_error(self):
        def runner(command, **kwargs):
            return {"command": command, "executed": True, "exit_code": None,
                    "stdout": "", "stderr": "", "error": "TEST_TIMEOUT", "timed_out": True}, b""

        result = profile.collect("adb", runner=runner)
        self.assertEqual(result["status"], "adb_error")
        self.assertEqual(result["error"], "TEST_TIMEOUT")


if __name__ == "__main__":
    unittest.main()
