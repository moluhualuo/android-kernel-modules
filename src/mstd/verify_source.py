#!/usr/bin/env python3
"""appmem-module (stealth build, module name "mstd") source contract checks.

Usage: python verify_source.py <dir>
Exit 0 = all required contracts hold. Required=False entries invert:
the pattern must NOT be present.
"""
import re
import sys
from pathlib import Path

CHECKS = [
    # (description, file, regex, required)
    ("不直接调用 kallsyms_lookup_name（5.7 起未导出）", "appmem.c",
     r"kallsyms_lookup_name\s*\(", False),
    ("经 kprobe 取 kallsyms_lookup_name 地址（5.7+ 未导出符号）", "appmem.c",
     r'kp\.symbol_name = "kallsyms_lookup_name"', True),
    ("运行期解析 module_mutex 指针（该全局无 EXPORT_SYMBOL）", "appmem.c",
     r'lookup\("module_mutex"\)', True),
    ("解析失败时拒绝隐藏（fail-safe：不无锁改链表）", "appmem.c",
     r"if \(!am_mod_mutex\)\s*\n\s*return -ENOENT", True),
    ("运行期解析 mm_access 指针（GKI 未导出）", "appmem.c",
     r'lookup\("mm_access"\)', True),
    ("运行期解析 access_remote_vm 指针（GKI 未导出）", "appmem.c",
     r'lookup\("access_remote_vm"\)', True),
    ("数据面符号缺失时拒绝 transfer（fail-safe）", "appmem.c",
     r"if \(!am_mm_access \|\| !am_access_remote_vm\)\s*\n\s*return -ENOENT", True),
    ("传输走运行期解析的 access_remote_vm", "appmem.c",
     r"am_access_remote_vm\(mm,", True),
    ("不引用 static 符号 module_kset", "appmem.c", r"\bmodule_kset\b", False),
    ("仅通过 THIS_MODULE 定位自身", "appmem.c", r"THIS_MODULE", True),
    ("list 邻居互指自校验（摘除前）", "appmem.c",
     r"node->prev->next != node \|\| node->next->prev != node", True),
    ("kobject 判定要求 kset 名为 module（6.1: kset->kobj.name）", "appmem.c",
     r'strcmp\(kobj->kset->kobj\.name, "module"\)', True),
    ("sysfs 侧使用 kobject_del 摘除", "appmem.c",
     r"kobject_del\(&mod->mkobj\.kobj\)", True),
    ("恢复侧 kobject_add 且 parent 来自保存值", "appmem.c",
     r"kobject_add\(&mod->mkobj\.kobj, am_saved_parent", True),
    ("kobject_del 前保存 parent（会被清零）", "appmem.c",
     r"am_saved_parent = mod->mkobj\.kobj\.parent", True),
    ("插回前校验邻居关系，拒绝破坏链表", "appmem.c",
     r"am_saved_prev->next != node \|\| am_saved_next->prev != node", True),
    ("open 与 ioctl 均检查 CAP_SYS_PTRACE", "appmem.c",
     r"capable\(CAP_SYS_PTRACE\)", True),
    ("每次 transfer 复查 am_mm_access(PTRACE_MODE_ATTACH_REALCREDS)", "appmem.c",
     r"am_mm_access\(task, PTRACE_MODE_ATTACH_REALCREDS\)", True),
    ("不把 FOLL_FORCE 传给 GUP 系列（尊重 VMA 权限）", "appmem.c",
     r"(get_user_pages|pin_user_pages|gup)[^\n]*FOLL_FORCE", False),
    ("modules 链表写入运行在 module_mutex 临界区内", "appmem.c",
     r"mutex_lock\(am_mod_mutex\)", True),
    ("init 走已持锁变体（load_module 持锁调 init）", "appmem.c",
     r"am_hide\(am_scrub_on_hide, true\)", True),
    ("exit 走已持锁变体（delete_module 持锁调 exit）", "appmem.c",
     r"__am_show_locked\(true\)", True),
    ("ioctl 路径走自行取锁变体（have_module_mutex=false）", "appmem.c",
     r"am_hide\(\(ctrl\.flags & APPMEM_F_SCRUB_NAME\) != 0, false\)", True),
    ("am_stealth_mutex 串行化 one-shot 状态变更", "appmem.c",
     r"DEFINE_MUTEX\(am_stealth_mutex\)", True),
    ("exit 防止对已 detach 设备二次 deregister（misc_list UAF）", "appmem.c",
     r"if \(!am_dev_detached\)\s*\n\s*misc_deregister", True),
    ("bind 成功后可自动 detach 设备", "appmem.c",
     r"am_detach_on_bind\s*\)\s*\n?\s*am_detach_device\(\)", True),
    ("模块描述中性化（不含 appmem/debug 特征字符串）", "appmem.c",
     r'MODULE_DESCRIPTION\("Generic memory access utility"\)', True),
    ("GPL 许可证（避免 taint）", "appmem.c", r'MODULE_LICENSE\("GPL"\)', True),
    ("UAPI ABI 版本 2", "appmem.h", r"#define APPMEM_ABI_VERSION\s+2", True),
    ("UAPI 控制三路 ioctl 齐备（DETACH/HIDE/STATUS）", "appmem.h",
     r"APPMEM_DETACH[\s\S]*APPMEM_HIDE[\s\S]*APPMEM_STATUS", True),
    ("UAPI scrub 旗标存在", "appmem.h",
     r"APPMEM_F_SCRUB_NAME\s+0x0001u", True),
    ("用户态复用同一 UAPI 头", "appmemctl.c", r'#include "appmem\.h"', True),
    ("用户态不重复定义 ioctl 号", "appmemctl.c", r"_IOW\('A'", False),
    ("模块名中性化（Kbuild 产物 mstd.ko）", "Kbuild",
     r"obj-\$\(CONFIG_APPMEM_DEBUG\)\s*\+=\s*mstd\.o", True),
    ("设备名参数化且默认中性", "appmem.c",
     r'char \*am_devname = "mstd"', True),
    ("扫描器只读：全程不引用 APPMEM_WRITE（写会断 COW，可被 smaps 察觉）",
     "appmemscan.c", r"APPMEM_WRITE", False),
    ("扫描器单次 open 单次 bind（避免 fork/exec 的周期性指纹）", "appmemscan.c",
     r"ioctl\(opt_fd, APPMEM_BIND", True),
    ("扫描器 chunk 大小随机化", "appmemscan.c",
     r"MIN_CHUNK \+ \(rnd32\(\) % ", True),
    ("扫描器 chunk 间隔随机化", "appmemscan.c",
     r"nanosleep\(&ts, NULL\)", True),
]

# Structural: userspace must reference at least one UAPI symbol it does not
# redefine (proves the header is the single source of truth).
STRUCTURAL = [
    ("用户态实际调用 UAPI 定义的三路数据 ioctl", "appmemctl.c",
     r"APPMEM_BIND|APPMEM_READ|APPMEM_WRITE"),
    ("用户态实际调用 UAPI 定义的控制 ioctl", "appmemctl.c",
     r"APPMEM_HIDE|APPMEM_DETACH|APPMEM_STATUS"),
]


def run(root: Path) -> int:
    failed = 0
    for desc, fname, pattern, required in CHECKS:
        path = root / fname
        text = path.read_text(encoding="utf-8", errors="replace")
        found = re.search(pattern, text) is not None
        ok = found if required else not found
        mark = "PASS" if ok else "FAIL"
        print(f"{mark}  {fname:<12} {desc}")
        if not ok:
            failed += 1

    for desc, fname, pattern in STRUCTURAL:
        path = root / fname
        text = path.read_text(encoding="utf-8", errors="replace")
        ok = re.search(pattern, text) is not None
        print(f"{'PASS' if ok else 'FAIL'}  {fname:<12} [structural] {desc}")
        if not ok:
            failed += 1

    total = len(CHECKS) + len(STRUCTURAL)
    if failed:
        print(f"\nFAILED: {failed}/{total} contract(s) violated")
        return 1
    print(f"\nOK: {total} contracts hold")
    return 0


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    sys.exit(run(root))
