#!/usr/bin/env python3
"""Strip the vfs_statx kretprobe path-hiding code from appmem.c (safe rollback).

Deletes by verified line numbers, back-to-front so nothing shifts.
Keeps UTF-8 and original newlines.

Source  : src/mstd/appmem.c.bak-kprobe-20261113  (756 lines)
Dest    : src/mstd/appmem.c
"""
import io
import sys

SRC = r"D:\xianmu\nh\android-kernel\src\mstd\appmem.c.bak-kprobe-20261113"
DST = r"D:\xianmu\nh\android-kernel\src\mstd\appmem.c"

with io.open(SRC, "r", encoding="utf-8", newline="") as f:
    lines = f.readlines()

print("source lines: %d\n" % len(lines))

# Verified anchors.
anchors = [
    (78, "am_hide_paths_spec"),
    (83, "module_param_named(hide_paths"),
    (84, "MODULE_PARM_DESC(hide_paths"),
    (174, "/*"),
    (175, "path hiding (stat filter)"),
    (316, "unregister_kretprobe(&am_statx_krp);"),
    (317, "}"),
    (705, "am_path_hide_init"),
    (738, "am_path_hide_exit"),
]

ok = True
for n, needle in anchors:
    got = lines[n - 1]
    hit = needle in got
    status = "OK" if hit else "MISMATCH -> " + got.rstrip()
    print("anchor %4d  %-42s %s" % (n, repr(needle), status))
    ok = ok and hit

if not ok:
    print("\nAbort: anchors moved, nothing written.")
    sys.exit(1)

# (first, last) inclusive, 1-based.
removals = [
    (737, 739),   # one-line comment + am_path_hide_exit(); + blank
    (701, 706),   # 4-line comment + am_path_hide_init(); + blank
    (83, 85),     # module_param_named(hide_paths) + MODULE_PARM_DESC x2
    (78, 78),     # static char *am_hide_paths_spec;
    (174, 318),   # whole path-hiding block: banner .. function end + blank
]

print()
for a, b in removals:
    print("removing %4d..%-4d (%2d lines): %s"
          % (a, b, b - a + 1, lines[a - 1].strip()[:64]))

for a, b in sorted(removals, key=lambda x: -x[0]):
    del lines[a - 1:b]

with io.open(DST, "w", encoding="utf-8", newline="") as f:
    f.writelines(lines)

print("\nresult lines: %d" % len(lines))

with io.open(DST, "r", encoding="utf-8") as f:
    body = f.read()
for bad in ("am_path_hide", "hide_paths", "am_statx_krp",
            "AM_MAX_HIDE_PATHS", "AM_APP_UID_MIN", "am_hide_path_count"):
    print("  residual %-20s: %d" % (bad, body.count(bad)))

print("\n--- init / exit ---")
for i, l in enumerate(lines):
    if "appmem_init(void)" in l or "appmem_exit(void)" in l:
        for j in range(i, min(i + 26, len(lines))):
            print("%4d: %s" % (j + 1, lines[j].rstrip()))
        print()
