#!/usr/bin/env python3
"""gen-manifest.py — 从 out/<plat> 目录自身扫描，重建 MANIFEST.md 与 SHA256SUMS

与 organize.py 的区别：organize.py 是「从 dist/ 生成视图」，本脚本是「从视图自身
生成清单」——搬运完成后唯一正确的做法，因为源目录已清空。
"""
import hashlib
import os
import struct
import sys

KVER = "6.1.138"
KMI = "android14-11"
ANDROID = "16"
SDK = "36"
SUFFIX = f"-{KVER}-{KMI}-a{ANDROID}sdk{SDK}"
KVER_FULL = "6.1.138-android14-11-g0c3d559bcd85-ab14529422"
PLAT = f"peridot-{KVER}-{KMI}-a{ANDROID}sdk{SDK}"

BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLATDIR = os.path.join(BUILD, "out", PLAT)


def sha256_of(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def sections(d):
    shoff = struct.unpack_from("<Q", d, 0x28)[0]
    shentsize = struct.unpack_from("<H", d, 0x3A)[0]
    shnum = struct.unpack_from("<H", d, 0x3C)[0]
    shstrndx = struct.unpack_from("<H", d, 0x3E)[0]
    raw = [struct.unpack_from("<IIQQQQ", d, shoff + i * shentsize) for i in range(shnum)]
    _, _, _, _, soff, ssize = raw[shstrndx]
    stab = d[soff:soff + ssize]

    def nm(o):
        e = stab.find(b"\0", o)
        return stab[o:e].decode("latin1") if o < len(stab) else ""

    return [(nm(r[0]), r[1], r[2], r[3], r[4], r[5]) for r in raw]


def ko_facts(p):
    d = open(p, "rb").read()
    f = {"name": os.path.basename(p), "size": len(d), "sha256": hashlib.sha256(d).hexdigest()}
    for name, typ, flags, addr, off, size in sections(d):
        if name == ".gnu.linkonce.this_module":
            f["tm"] = size
        elif name == "__versions":
            f["vers"] = size // 64 if size else 0
        elif name == ".modinfo":
            for item in d[off:off + size].split(b"\0"):
                if b"=" in item:
                    k, v = item.decode("utf-8", "replace").split("=", 1)
                    if k in ("vermagic", "license", "name", "srcversion"):
                        f[k] = v
    return f


def elf_arch(p):
    h = open(p, "rb").read(64)
    if h[:4] != b"\x7fELF":
        return "not ELF"
    cls, = struct.unpack_from("<B", h, 4)
    mach, = struct.unpack_from("<H", h, 0x12)
    link = ""
    # 静态 vs 动态：有 PT_INTERP 就是动态
    try:
        e_phoff = struct.unpack_from("<Q", h, 0x20)[0]
        e_phnum = struct.unpack_from("<H", h, 0x38)[0]
        if e_phoff and e_phnum:
            ph = open(p, "rb").read()
            for i in range(e_phnum):
                t, = struct.unpack_from("<I", ph, e_phoff + i * 56)
                if t == 3:
                    link = " dynamic"
                    break
    except Exception:
        pass
    if cls == 2 and mach == 183:
        return "aarch64" + (link or " static")
    return f"class={cls} machine={mach}"


def main():
    if not os.path.isdir(PLATDIR):
        sys.exit(f"缺目录 {PLATDIR}")

    moddir = os.path.join(PLATDIR, "module")
    bindir = os.path.join(PLATDIR, "bin")
    shdir = os.path.join(PLATDIR, "sh")
    hostdir = os.path.join(PLATDIR, "host")
    pdir = os.path.join(PLATDIR, "patches")
    ddir = os.path.join(PLATDIR, "docs")

    mods = [ko_facts(os.path.join(moddir, n)) for n in sorted(os.listdir(moddir))
            if n.endswith(".ko")]
    bins = []
    for n in sorted(os.listdir(bindir)):
        p = os.path.join(bindir, n)
        bins.append({"name": n, "size": os.path.getsize(p),
                     "sha256": sha256_of(p), "arch": elf_arch(p)})

    L = []
    L.append(f"# {PLAT}\n")
    L.append("## 平台真值（全部来自设备实测）\n")
    L.append("| 项 | 值 | 来源 |")
    L.append("| --- | --- | --- |")
    L.append("| 设备代号 | `peridot` | `getprop ro.product.device` |")
    L.append("| 型号 | `24069RA21C`（Redmi Turbo 3） | `getprop ro.product.model` |")
    L.append(f"| 内核完整版本 | `{KVER_FULL}` | `uname -r` |")
    L.append(f"| KMI 分支 | `{KMI}` | `uname -r` 内嵌字段，决定 ABI |")
    L.append(f"| Android | `{ANDROID}` / SDK `{SDK}` | `getprop ro.build.version.release` / `.sdk` |")
    L.append("| 系统 | `OS3.0.303.0.WNPCNXM` | `getprop ro.build.version.incremental` |")
    L.append("| 架构 / 页 | `aarch64` / 4 KiB | `uname -m` / `getconf PAGESIZE` |")
    L.append("| 编译机 clang | 17.0.2 | `/proc/version` |")
    L.append("")
    L.append(f"> `{KMI}` 是 **KMI 代号**，不是设备 Android 版本。设备跑 Android {ANDROID}，")
    L.append(f"> 内核却仍在 `{KMI}` 这条 GKI 线上——所以目录名把两个都写进去。\n")

    L.append(f"## 内核模块 `module/`\n")
    L.append("| 文件 | 大小 | this_module | __versions | license | sha256[:16] |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for m in mods:
        L.append("| `{}` | {} | **{}** | {} | {} | `{}` |".format(
            m["name"], f'{m["size"]:,}', m.get("tm", "?"),
            m.get("vers", "?"), m.get("license", "?"), m["sha256"][:16]))
    L.append("")
    L.append("`this_module` = `.gnu.linkonce.this_module` 段大小，即编译期 `sizeof(struct module)`。")
    L.append("设备 ABI 基线 `android/abi_gki_aarch64.stg` 为 **1088**；编译树缺")
    L.append("`CONFIG_DEBUG_INFO_BTF_MODULES` 时会得到 1024，装得进内核但访问")
    L.append("`exit`/`refcnt` 等尾部字段会踩错内存。\n")
    L.append("vermagic（四个模块相同）：\n")
    L.append(f"```\n{KVER_FULL} SMP preempt mod_unload modversions aarch64\n```\n")
    L.append("带 `__versions` 时内核走 `same_magic(a,b,true)` 跳过版本前缀、只比特性位，")
    L.append("但 CRC 必须逐条匹配；`__versions` 为空则整串比较，本平台会拒。\n")

    L.append(f"## 用户态二进制 `bin/`\n")
    L.append("| 文件 | 大小 | 架构 | sha256[:16] |")
    L.append("| --- | --- | --- | --- |")
    for b in bins:
        L.append("| `{}` | {} | {} | `{}` |".format(
            b["name"], f'{b["size"]:,}', b["arch"], b["sha256"][:16]))
    L.append("")
    L.append("`appmemctl` / `modhidectl` / `appmemscan` 是功能 CLI；")
    L.append("`bench` / `memscan` / `memtruth` / `memdump` 是测量工具（吞吐、扫描、")
    L.append("已知真值比对、整块 dump），只有 `install --all` 才推。\n")

    shs = sorted(os.listdir(shdir)) if os.path.isdir(shdir) else []
    hosts = sorted(os.listdir(hostdir)) if os.path.isdir(hostdir) else []
    L.append(f"## 设备侧脚本 `sh/`（{len(shs)} 个）\n")
    L.append("```")
    for n in shs:
        L.append(n)
    L.append("```\n")
    if hosts:
        L.append(f"## 主机侧脚本 `host/`（{len(hosts)} 个）\n")
        L.append("```")
        for n in hosts:
            L.append(n)
        L.append("```\n")

    if os.path.isdir(pdir) and os.listdir(pdir):
        L.append("## 源码补丁 `patches/`\n")
        for n in sorted(os.listdir(pdir)):
            L.append(f"- `{n}`")
        L.append("")

    if os.path.isdir(ddir) and os.listdir(ddir):
        L.append("## 文档 `docs/`\n")
        for n in sorted(os.listdir(ddir)):
            L.append(f"- `{n}`")
        L.append("")

    L.append("## 本轮新增（2026-11-13 stealth 部署组）\n")
    L.append("设备侧脚本 `sh/`：\n")
    L.append("| 脚本 | 作用 |")
    L.append("| --- | --- |")
    L.append("| `load-stealth.sh` | **正式加载入口**：`hide_on_load=1 scrub_on_hide=1 devname=<随机串>` |")
    L.append("| `verify-stealth.sh` | app 视角可达性一次性验证 + 清空 `/data/local/tmp` |")
    L.append("| `soak-stealth.sh` | 连续 5 轮操作 + 收尾清理（证明不是一次性可用）|")
    L.append("| `relocate-tools.sh` | 工具从 `/data/local/tmp` 搬到 `/data/adb/mstd/tools`：只重写文本文件的路径、`chmod 700`、递归 `chcon u:object_r:adb_data_file:s0` |")
    L.append("| `deploy-file.sh` | root 侧 `cp` + `chown/chmod` + 标签修正，避开 app 可读的 `shell_data_file` 目录 |")
    L.append("| `run-probe.sh` | app 视角完整输出采集（stat 探针 + 目录枚举）|")
    L.append("| `load-safe.sh` | **仅对照留档**：不注入任何 `kprobe`/`hide_paths` 的安全加载变体，不要用于生产 |")
    L.append("")
    L.append("主机侧探针源码（编译产物在 `build/tools/`，不随本目录分发）：\n")
    L.append("- `build/tools/statprobe.c` → `statprobe-aarch64`：以 `--uid 10123 --con u:r:untrusted_app:s0` 模拟 app 域做 stat/access/open 三态探测")
    L.append("- `build/tools/dirp.c` → `dirp-aarch64`：同域 `opendir` 枚举探针（证明 `/sys/class/misc`、`/dev` 列不出来）")
    L.append("")
    L.append("文档 `docs/STEALTH-DEPLOY.md`：三条路线对照（A 名字可猜 / B detach 一次性 / **C 随机名采用**）、")
    L.append("app 视角实测表、`devname=z8k2vq` 的边界（知道真名可 stat、`open` 仍 EACCES）、卸载只能重启。\n")
    L.append("`mstd.ko` 本轮重编为 342,712 B / `sha256 fe76c7c4f0b8d079…`（旧版 338,568 B / `6d5f6a75680d75df…`）。\n")

    L.append("## 自检\n")
    L.append("```bash")
    L.append("# 四步质量门（清单哈希 / this_module / vermagic / 架构 / 脚本语法）")
    L.append("wsl -- bash -lc 'cd /mnt/d/xianmu/nh/android-kernel && python3 build/tools/verify-out.py'")
    L.append("```")
    L.append("")
    L.append("本文件与 `SHA256SUMS` 均由 `build/tools/gen-manifest.py` 从目录自身扫描生成；")
    L.append("文件增删后重跑该脚本即可，不要手改清单。\n")

    L.append("## 用法（正式路线：stealth 部署）\n")
    L.append("```bash")
    L.append("# 1) PC 侧：把 .ko 与工具推到 root-only 目录（/data/adb/mstd，app 域零 allow）")
    L.append("ADB=/mnt/e/platform-tools/adb.exe ./sh/install" + SUFFIX + ".sh")
    L.append("")
    L.append("# 2) 设备侧：搬运 + 文本路径重写 + chmod 700 + chcon（/data/local/tmp 清空）")
    L.append("su -c 'sh /data/adb/mstd/tools/relocate-tools.sh'")
    L.append("")
    L.append("# 3) 正式加载：随机 devname + hide_on_load + scrub_on_hide，勿加 detach_on_bind")
    L.append("su -c 'sh /data/adb/mstd/tools/load-stealth.sh'")
    L.append("")
    L.append("# 4) 自检")
    L.append("su -c '/data/adb/mstd/tools/appmemctl -d /dev/<devname> status'")
    L.append("```\n")
    L.append("`/data/local/tmp` 的 SELinux 标签是 `shell_data_file`，对 `untrusted_app_all` 全放行，")
    L.append("libtersafe/ACE 也把它列在可疑位置上——所以该目录**必须保持为空**，")
    L.append("正式部署只走 `/data/adb/mstd`。\n")
    L.append("`sh/install" + SUFFIX + ".sh` 与 `sh/install-device" + SUFFIX + ".sh`")
    L.append("是通用推送脚本（推 `/data/local/tmp` 并建短名链接），**只用于 L0/L1 门禁阶梯实验**")
    L.append("（`hello` / `hello_misc`），不要用于正式部署。\n")
    L.append("内核不看 `.ko` 文件名，只读模块内 `name` 字段——改名不影响 `insmod`/`rmmod`。")
    L.append("短名链接只为兼容仍按 `mstd.ko` / `appmemctl` 硬编码的既有脚本。\n")

    out = "\n".join(L) + "\n"
    open(os.path.join(PLATDIR, "MANIFEST.md"), "w", encoding="utf-8").write(out)

    # SHA256SUMS
    entries = []
    for root, _, files in os.walk(PLATDIR):
        for n in files:
            if n == "SHA256SUMS":
                continue
            p = os.path.join(root, n)
            rel = os.path.relpath(p, PLATDIR).replace("\\", "/")
            entries.append((sha256_of(p), rel))
    entries.sort(key=lambda x: x[1])
    with open(os.path.join(PLATDIR, "SHA256SUMS"), "w", encoding="utf-8") as fh:
        for h, rel in entries:
            fh.write(f"{h}  {rel}\n")

    print(f"MANIFEST.md：{len(mods)} 模块 / {len(bins)} 二进制 / {len(shs)} 设备脚本 / "
          f"{len(hosts)} 主机脚本")
    print(f"SHA256SUMS：{len(entries)} 条")


if __name__ == "__main__":
    main()
