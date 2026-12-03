# mstd device load

- Target: peridot / 24069RA21C, kernel 6.1.138-android14-11-g0c3d559bcd85-ab14529422.
- Existing module SHA-256 matched the local delivery package.
- insmod returned 0; /proc/modules contained mstd; /dev/mstd was present.
- Mode: visible debug mode; hidden=0, dev_detached=0, name_scrubbed=0.
- Built-in child-process read/write/restore self-test reported PASS.
- Kernel taint was 5636 both before loading and after the self-test.
- The following log-collection command ended with ADB return code 255 before kernel logs were collected.
- Subsequent ADB enumeration found no devices; waiting 20 seconds did not restore connectivity.
- Current device uptime and module state are unconfirmed. This is not a completed stability acceptance test.
- No reboot, reload, module hiding, or autostart configuration was performed.
- ADB disconnect alone does not establish whether the phone rebooted, crashed, or lost its USB connection.

Evidence:
- mstd-debug-load.json
- mstd-debug-verification.json
- mstd-device-connectivity.json

## Recovery and successful retest (2026-11-20)

The earlier connectivity issue was resolved by restarting the host ADB service. Device uptime increased from 217134.23 seconds at insertion to 217705.42 seconds after reconnect, confirming that the phone had not rebooted in between. The original mstd instance remained loaded, so no second insertion was performed.

Three consecutive built-in child-process read/write/restore tests passed. Final state: abi_version=2, hidden=0, dev_detached=0, name_scrubbed=0; /proc/modules reported mstd Live. Kernel taint remained 5636. The captured kernel log covers this retest interval and contains no matching Oops, panic, BUG, Call trace, WARNING, or mstd failure messages during that interval.

The earlier uncertainty about device connectivity and loaded state is resolved by this follow-up. This was a short functional retest, not a long-duration stability test.

Evidence: mstd-selftest-20261120T024209Z.json.
