#!/usr/bin/env python3
"""
modhide 源码契约检查。

这些断言覆盖的是"改一行就静默失效"的地方：偏移校准、恢复路径、能力检查、
ABI 版本。它不证明模块能编译、能加载或能隐藏——那需要目标内核与真机。
退出码 0 = 全部通过，1 = 有断言失败。
"""
import argparse
import re
import sys
from pathlib import Path

CHECKS = [
    # (描述, 文件名, 正则, 必须出现)
    ("不直接调用 kallsyms_lookup_name（5.7 起未导出）", "modhide.c",
     r"kallsyms_lookup_name\s*\(", False),
    ("经 kprobe 取 kallsyms_lookup_name 地址（5.7+ 未导出符号）", "modhide.c",
     r'kp\.symbol_name = "kallsyms_lookup_name"', True),
    ("运行期解析 module_mutex 指针（该全局无 EXPORT_SYMBOL）", "modhide.c",
     r'lookup\("module_mutex"\)', True),
    ("解析失败时拒绝隐藏（fail-safe：不无锁改链表）", "modhide.c",
     r"if \(!mh_mod_mutex\)\s*\n\s*return -ENOENT", True),
    ("不引用 static 符号 module_kset", "modhide.c",
     r"\bmodule_kset\b", False),
    ("仅通过 THIS_MODULE 定位自身 list", "modhide.c",
     r"&mod->list|&mod->mkobj\.kobj", True),
    ("list 偏移有前后邻居自校验", "modhide.c",
     r"next->prev != lh \|\| prev->next != lh", True),
    ("kobject 判定要求 kset 名为 module", "modhide.c",
     r'strncmp\(setname, "module", 6\)', True),
    ("sysfs 侧使用 kobject_del 摘除", "modhide.c",
     r"kobject_del\(", True),
    ("恢复侧使用 kobject_add 且父节点来自保存值", "modhide.c",
     r"kobject_add\(", True),
    ("恢复前校验邻居关系，拒绝破坏链表", "modhide.c",
     r"prev->next != next \|\| next->prev != prev", True),
    ("ioctl 检查 CAP_SYS_MODULE 或 CAP_SYS_ADMIN", "modhide.c",
     r"capable\(CAP_SYS_MODULE\)", True),
    ("kobject_del 前保存 parent（会被清零）", "modhide.c",
     r"kobj_parent = parent|mh\.kobj_parent = parent", True),
    ("misc_register / misc_deregister 成对", "modhide.c",
     r"misc_deregister\(&mh_device\)", True),
    ("GPL 许可证（copy 类 GPL-only 符号与 taint 语义）", "modhide.c",
     r'MODULE_LICENSE\("GPL"\)', True),
    ("UAPI 有 ABI 版本常量（v2：detach_dev 语义）", "modhide.h",
     r"#define MODHIDE_ABI_VERSION\s+2", True),
    ("UAPI 三路 ioctl 编号齐备", "modhide.h",
     r"MODHIDE_STATUS.*MODHIDE_HIDE|MODHIDE_HIDE.*MODHIDE_SHOW", True),
    ("UAPI detach 旗标存在", "modhide.h",
     r"MODHIDE_F_DETACH_DEV\s+0x0002u", True),
    ("用户态复用同一 UAPI 头", "modhidectl.c",
     r'#include "modhide\.h"', True),
    ("用户态不重复定义 ioctl 号", "modhidectl.c",
     r"_IOR\('H'", False),
    ("modules 链表写入运行在 module_mutex 临界区内", "modhide.c",
     r"mutex_lock\(mh_mod_mutex\)", True),
    ("init/exit 回调走已持锁变体（load_module/delete_module 持锁调回调）",
     "modhide.c", r"__mh_hide\([^)]*true\)|__mh_show\(true\)", True),
    ("ioctl 路径走自行取锁变体（have_module_mutex=false）", "modhide.c",
     r"__mh_hide\([^)]*false\)|__mh_show\(false\)", True),
    ("detach 后 show 用 misc_register 重建设备", "modhide.c",
     r"misc_register\(&mh_device\)", True),
    ("exit 防止对已 detach 设备二次 deregister（misc_list UAF）", "modhide.c",
     r"if \(!mh\.dev_detached\)\s*\n\s*misc_deregister", True),
]


def strip_comments(text: str) -> str:
    """去掉 C 注释，避免"设计说明里提到的符号"被当成实际引用。"""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()

    failures = []
    for desc, fname, pattern, must in CHECKS:
        path = root / fname
        if not path.is_file():
            failures.append(f"{fname}: 文件缺失（{desc}）")
            continue
        text = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
        hit = re.search(pattern, text, re.S) is not None
        if hit != must:
            state = "缺少" if must else "仍然存在"
            failures.append(f"{fname}: {state} /{pattern}/ （{desc}）")
        else:
            print(f"PASS  {fname:14s} {desc}")

    # 结构性检查：隐藏与恢复必须都在同一个 mutex 保护下调用
    src = strip_comments(
        (root / "modhide.c").read_text(encoding="utf-8", errors="replace"))
    if not re.search(r"mutex_lock_interruptible\(&mh\.lock\)", src):
        failures.append("modhide.c: ioctl 未持有 mh.lock")
    else:
        print("PASS  modhide.c      ioctl 串行化锁存在")

    if failures:
        print("\nFAILED:")
        for f in failures:
            print("  -", f)
        return 1
    print(f"\nOK: {len(CHECKS) + 1} 项源码契约通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
