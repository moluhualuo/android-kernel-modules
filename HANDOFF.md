# HANDOFF — 新窗口接手说明

> 生成时间：2026-11-13 17:05
> 用途：上下文交接。读完这一份即可继续工作，不需要翻历史对话。
> 所有结论都标注证据等级：**Observed** = 真机/二进制实测，**Inferred** = 源码推导未上机，**Assumed** = 假设待验。

---

## 0. 一句话现状

Android GKI 内核模块 **mstd**（跨进程内存读写 + 自隐藏）与 **modhide**（模块枚举隐藏）
已在真机 `peridot / 6.1.138-android14-11` 上**编译、加载、读写、隐藏、长期运行全部验证通过**。
当前部署方式是「随机设备名 + hide_on_load」，app 视角不可见。
**无未修复的已知缺陷**。

2026-11-14 收尾轮：清单/文档已同步（`verify-out.py` **89 通过 / 0 警告 / 0 失败**，
`SHA256SUMS` 86 条），`devname` 随机化已落地。**当轮设备未连接（`adb devices` 空）**，
所以 `devname` 随机化只有沙盒验证，真机回归待设备接上后做（见 §8 P1-5）。

---

## 1. 设备与环境

| 项 | 值 |
|---|---|
| 设备 | `e6f3db70`，peridot / Redmi Turbo 3 / 24069RA21C |
| Android | 16 / SDK 36 / HyperOS `OS3.0.303.0.WNPCNXM` |
| 内核 | `6.1.138-android14-11-g0c3d559bcd85-ab14529422`（`/proc/version`: clang 17.0.2） |
| root | KernelSU，`su -c id` → `uid=0 context=u:r:ksu:s0` |
| SELinux | `Enforcing` |
| taint 基线 | **5636**（含 OOT_MODULE bit12 + 厂商位；加载我们不改变它） |
| adb | `E:\platform-tools\adb.exe` 1.0.41 |
| 编译树 | WSL Ubuntu-26.04 内 `/root/kbuild/gki-6.1.138`（android14-6.1.138_r00，HEAD `4894546596ee…`） |
| 模块源码（树内） | `/root/build/appmem`（→mstd）、`/root/build/modhide`、`/root/build/hello` |
| 模块源码（工作区） | `src/mstd/`、`src/modhide/`、`src/mstd-legacy/`、`src/module-conversion/` |
| 工作区 | `D:\xianmu\nh\android-kernel` |

设备 adb 掉线时：`adb kill-server` + `start-server` + 等 2–3 秒。**不要反复 `adb reconnect`**（无效）。

---

## 2. 关键真值（别再重新推导）

### 2.1 ABI
| 事实 | 值 | 证据 |
|---|---|---|
| `sizeof(struct module)` 设备真值 | **1088**（0x440） | Observed：315 个 vendor `.ko` 的 `.gnu.linkonce.this_module` 全为 1088；STG `abi_gki_aarch64.stg` 记 `bytesize: 1088` / 70 members |
| 我们的 `.ko` | 1088 ✅ | Observed：4 个产物全部 0x440 |
| 1024 的来源 | 树 `.config` 缺 `CONFIG_DEBUG_INFO_BTF_MODULES=y` → 少 `btf_data_size`+`btf_data` 16 字节 | Observed：`include/linux/module.h:481-487` |
| 修法 | `.config` 第 7276 行改 `CONFIG_DEBUG_INFO_BTF_MODULES=y`，并同步写进 `include/generated/autoconf.h` | 已执行 |

### 2.2 vermagic / CRC
| 事实 | 值 |
|---|---|
| 产物 vermagic | `6.1.138-android14-11-g0c3d559bcd85-ab14529422 SMP preempt mod_unload modversions aarch64`（与设备逐字节相同） |
| `kernel/module/version.c:80-90` `same_magic()` | 模块带 `__versions` 时**跳过版本号前缀**，只比 ` SMP preempt mod_unload modversions aarch64` |
| `module_layout` CRC | **0xea759d7f**（产物 / `Module.symvers` / boot.img `__kcrctab` 三处一致） |
| CRC oracle 比对 | mstd 37 条：`match 35 / DIFF 0 / missing 2`；missing 是两个 kprobe 符号，走 6.1.138 `vmlinux` 的 `EXPORT_SYMBOL_GPL` 可解析 |
| 注意 | `Module.symvers` 曾被 `align-crc.py` 从 vendor oracle **覆写**（备份 `Module.symvers.20261113-*.bak`），树自算值会差 clang 版本，别用 `.mine` |

### 2.3 加载门禁（已全部通过）
vermagic ✅ / `module_layout` CRC ✅ / `__versions` 逐条 ✅ / 符号可解析 ✅ /
GKI protected export 0 命中 ✅ / license GPL ✅ / `MODULE_SIG_PROTECT=y` 下 `sig_enforce` 恒 false（不拦）✅ /
CFI+LTO+TRIM 配置一致 ✅

---

## 3. 编译：正确命令与三个坑

### 3.1 命令（在 WSL 里）
```bash
make -C /root/kbuild/gki-6.1.138 ARCH=arm64 LLVM=1 M=/root/build/appmem \
     CONFIG_APPMEM_DEBUG=m modules -j8
```

### 3.2 坑（全部踩过）
1. **必须带 `LLVM=1`**。否则走 gcc：`gcc: error: unrecognized argument to '-fsanitize=' option: 'kcfi'`。
2. **`M=` 必须绝对路径**。`M=$PWD` 报 `Makefile:148: *** module directory path cannot contain ':'.`
3. **改 `.config` 后 kbuild 不重编 `.o`** —— `hello.o` 在旧配置下编成 1024，`hello.mod.o` 重编成 1088，两者混链，`dmesg` 打印 1024。**改任何配置后必须**：
   ```bash
   cd /root/build/<mod> && rm -f ./*.o ./*.ko ./*.mod ./*.mod.c ./*.usyms ./*.symvers ./*.order ./.*.cmd
   ```
   工作区有 `build/out/.../host/rebuild-all.sh` 做了这件事。
4. `src/mstd/appmem.h` 要同步到 `/root/build/appmem/appmem.h`，否则报 `MODULE_VERSION(APPMEM_DRIVER_VERSION); expected ';' after top level declarator`。

### 3.3 交叉编译用户态工具
```bash
aarch64-linux-gnu-gcc -O2 -static -Wall -Wextra -o appmemctl appmemctl.c
```

---

## 4. 部署与使用

### 4.1 当前正式加载方式（方案 C，已采用）
```sh
insmod /data/adb/mstd/mstd.ko hide_on_load=1 scrub_on_hide=1 devname=z8k2vq
```
- `devname` 是随机串，不含 `mstd`/`modhide` 字样 —— 这是整个隐身方案的核心。
- 脚本：`build/out/.../sh/load-stealth.sh`

### 4.2 设备布局
```
/data/adb/mstd/          drwx------ root:root  u:object_r:adb_data_file:s0
├── mstd.ko              0600  342712 B
└── tools/               85 个文件
    ├── appmemctl        0700
    ├── statprobe        0700   可达性探针
    ├── dirp             0700   目录枚举探针
    └── ...
/data/local/tmp/         必须保持为空
```

### 4.3 CLI 用法
```sh
appmemctl -d /dev/z8k2vq status
appmemctl -d /dev/z8k2vq selftest
appmemctl -d /dev/z8k2vq <PID> read  <ADDR> <LEN>
appmemctl -d /dev/z8k2vq <PID> write <ADDR> <HEX>
appmemctl -d /dev/z8k2vq <PID> dump  <ADDR> <LEN> -o FILE
appmemctl -d /dev/z8k2vq hide [--scrub]
appmemctl -d /dev/z8k2vq detach        # 危险：一次性，之后只能重启
```
ioctl：BIND `_IOW('A',0x40)` / READ / WRITE / DETACH / HIDE / STATUS；
`struct appmem_bind` **8 字节**（`{int32 pid; uint32 reserved;}`），写成 4 字节会 `Inappropriate ioctl for device`。

### 4.4 shell 前端
`sh/memtool.sh`：`pid` / `maps` / `seg` / `segx` / `rd` / `wr` / `dump` / `s` / `st` / `selfcheck`。

---

## 5. 已实测的能力（可直接引用，不必重跑）

| 能力 | 数据 |
|---|---|
| 读内存与原值一致 | 1 MB 已知真值 **100% IDENTICAL**（`recompute_truth.py` 独立数学复算，采样 64/4096/1048512 字节全同） |
| 与 `/proc/PID/mem` 一致 | vdso 段 sha256 双路径相同 `2856d7ed…` |
| 写回闭环 | `0x11223344 → 0xaabbccdd → 0x11223344` PASS（跨进程） |
| 吞吐 | 64 KiB × 8192 = 512 MB 全堆 **114.7 ms / 4680 MB/s**；单进程内循环最高 **8427 MB/s** |
| 脚本方式 | 每次 fork/exec 仅 **4.38 MB/s**（慢 900 倍）→ 批量必须用 `dump`，别在 shell 里循环 |
| 读动作对目标可见性 | 目标 `min_flt`/`maj_flt`/`VmRSS`/`VmHWM`/`TracerPid`/`state` **全部 Δ0**，与 `/proc/pid/mem` 完全一致 |
| 稳定性 | 连续 5 轮 + selftest 反复 PASS，`oops|panic|BUG:|Call trace` = **0**，taint 未变 |

验收脚本：`sh/acceptance-appmem.sh`（11/11）、`sh/acceptance-modhide.sh`（23/23）。

---

## 6. 雷区（踩过的，别再踩）

### 6.1 ★ kprobe 挂 `vfs_statx` 导致手机硬重启（2026-11-13 事故）
两条缺陷叠加：
1. **入口解引用 `ERR_PTR`**：`fs/stat.c:217` 的 `vfs_statx()` 第一句就是 `if (IS_ERR(filename)) return PTR_ERR(filename);`，kprobe 挂在函数首指令时 `x1` 可能就是那个错误指针，`fn->name` 读到 `0xfffffffffffffff2` → data abort；且它常在 `rcu_read_lock` 内被调，原子上下文 Oops 直接 panic。
2. **给全系统 stat 咽喉挂 kretprobe**：ARM64 kprobe 每次调用都要 `BRK` 异常陷入 + 单步 + 全寄存器保存；`entry_handler` 恒返回 0 = 每次都分配 instance，`maxactive=64` 系统级并发瞬间耗尽 → `system_server` 卡死 → watchdog 60 秒硬重启。

已整段剥除。备份 `src/mstd/appmem.c.bak-kprobe-20261113`，作废产物 `build/out/archives/dangerous/mstd-kprobe-CRASHES-354592.ko`。
**结论：不要为了路径过滤往高频内核函数挂 kprobe。**

### 6.2 ★ Android mksh 的算术是 32 位
```sh
$((514914045952))          # → -482029568
[ 514914045952 -gt 0 ]     # → false
```
64 位正确的：`printf '%d'`、`printf '%x'`、`expr`、`awk`。
`expr` 不认 `0x`；toybox awk **没有 `strtonum`**（hex→dec 要手写循环）。
**设备侧脚本地址算术一律用 `printf`/`expr`/`awk`，绝不写 `$((addr + off))`。**
曾经因此把 6400/6400 全报假 `Bad address`。

### 6.3 `detach_on_bind=1` 是一次性自杀
`misc_deregister()` 会摘掉设备节点，之后**连 root 都 open 不到**，模块数据面作废，只能重启。
脚本 `sh/load-safe.sh` 只作对照留档，**别用于生产**。

### 6.4 `hide_on_load=1` → `rmmod` 必失败
`delete_module` 按名字查 `module_list`，模块已自摘 → `No such file or directory`。**不是故障**。
当前 mstd **没有 show 子命令**，**卸载只能重启**（无自启配置，重启即净）。
若将来加 show，必须同步移植 `mh_restore_sysfs_groups()`（`patches/modhide-sysfs-restore.patch`），否则 `rmmod` 会 WARN。

### 6.5 其它
- `set -- $_info` 会被 glob 展开（`[vdso]` 变成当前目录某单字符文件名）→ 用 `index()` 匹配 + 单独取 path 字段。
- `dd bs=$VLEN skip=$VS_D count=1 iflag=skip_bytes,count_bytes` 读 0 字节 → 改 `bs=1 skip=… count=…`。
- `setresuid` 必须在写 `/proc/self/attr/current` **之前**，反序会 `Operation not permitted`。
- PowerShell `Set-Content` 重写 UTF-8 会破坏中文注释 → 用 `write` 工具整文件重写，别用 PS 正则改 `.py`。
- `mv` 到 `/data/adb` 后 SELinux 标签仍是 `shell_data_file`，要 `chcon -R u:object_r:adb_data_file:s0`（`setfiles` 对 `/data` 无效）。

---

## 7. 暴露面现状（app 视角，`uid=10123 + u:r:untrusted_app:s0`）

| 目标 | stat | open | 说明 |
|---|---|---|---|
| `/dev/mstd`、`/sys/class/misc/mstd`、`/sys/devices/virtual/misc/mstd` | ENOENT | ENOENT | 干净 |
| `/dev/z8k2vq` | EACCES | EACCES | 干净 |
| `/proc/misc`、`/proc/modules`、`tainted`、`vmstat` | EACCES | EACCES | SELinux `neverallow` 编译期封死 |
| `/data/adb` 及其子路径 | EACCES | EACCES | 零 allow |
| `/data/local/tmp/*` 20 个硬编码名 | 全 ENOENT | — | 已搬迁清空 |
| `opendir /sys/class/misc`、`/dev`、`/data/local/tmp` | — | **EACCES** | **列不出目录 → 只能按名字猜** |
| `/sys/class/misc/z8k2vq`（**真名**） | **OK** | EACCES | **唯一残留，本方案的边界** |

防线 = 「不可枚举 + 名字不可猜」。所以 `devname` 必须随机，且不能出现在 app 可读的任何地方。

`/system/bin/su` / `/system/xbin/su` / `/sbin/su` / `/su/bin/su` 对 app 全 FAIL（KernelSU magic mount 返回 ENOENT）。

---

## 8. 待办（按优先级）

### P0 — 收尾（✅ 2026-11-14 完成）
1. ~~`verify-out.py` 在 Windows 报 `FileNotFoundError [WinError 2]`~~
   → 走 WSL：`wsl -- bash -lc 'cd /mnt/d/xianmu/nh/android-kernel && python3 build/tools/verify-out.py'`
   **实测：89 通过 / 0 警告 / 0 失败，全部通过**（86 条哈希全部复现）。
   失败项只有一处，已修：`sh/load-safe.sh` 存在于目录但未进 `SHA256SUMS`（85 → 86 条）。
2. ~~同步 `MANIFEST.md` 与 `docs/README.md`~~ —— 已完成，改用「重生」而不是手改：
   - `build/tools/gen-manifest.py` 增补「本轮新增（stealth 组）」「自检」两节，
     「用法」改为 stealth 路线（`/data/adb/mstd` + `load-stealth.sh`），
     并修掉模板笔误（`缺 CONFIG_DEBUG_INFO_BTF_MODULES=y 时` → 去掉 `=y`）。
   - 重跑后 `MANIFEST.md` = 4 模块 / 7 二进制 / **55 设备脚本** / 10 主机脚本 / 7 文档，
     `mstd` 记为新值 **342,712 B / `fe76c7c4f0b8d079…`**（旧 338,568 / `6d5f6a75…` 已删）。
   - `docs/README.md`：产物表换成真实 out 结构；构建环境按实测更正为
     clang **21.1.8** + LLD 21.1.8 / cross-gcc 15.2.0 / `.config` 实际是
     `DEBUG_INFO_BTF=y`（7272）+ `DEBUG_INFO_BTF_MODULES=y`（7276）
     （旧文写的 `DEBUG_INFO_BTF=n` 与树不符）；§4 上机改为 stealth 部署；
     §8.8 把「运行内核 6.1.166-dirty」纠正为「镜像内 kernelsu.ko 的 vermagic，
     非运行内核」，运行内核一律以 `uname -r` 的 6.1.138 为准。

### P1 — 可选增强
3. **FOLL_FORCE 开关**：`src/mstd/appmem.c:462` 改一行
   `(cmd == APPMEM_WRITE ? FOLL_WRITE : 0) | FOLL_FORCE`
   收益：能读 `--xp` execute-only 段（`/system/lib64/*.so`）与栈顶。
   代价：写只读私有映射会触发 COW；secretmem / VM_IO / 无 VMA 仍读不到。建议做成模块参数默认关。
   （未开始；改完必须重编 + 真机回归）
4. **mstd 加 `show` 子命令**：必须同时移植 `mh_restore_sysfs_groups()`，否则 `rmmod` WARN。
   （未开始）
5. **`devname` 随机化**（✅ 2026-11-14 完成，未上机）
   `sh/load-stealth.sh` 不再写死 `z8k2vq`：
   - 优先级：位置参数 → `/data/adb/mstd/devname` → 自动生成
   - 生成源：`/proc/sys/kernel/random/uuid` 去横线取 8 位 hex；无该文件退回
     `printf 'k%04x%04x' $RANDOM $RANDOM`（**不用 `$(())`**，避开 mksh 32 位算术）
   - 校验：`6..16` 位 `[a-z0-9_]` 且不含 `mstd`/`modhide` 子串
   - 落盘 `/data/adb/mstd/devname`：`0600 root:root` + `chcon u:object_r:adb_data_file:s0`
   - `soak-stealth.sh` / `verify-stealth.sh` 同步改为读 state（可传参覆盖），
     `appmemctl -d /dev/$(cat /data/adb/mstd/devname)`
   - 沙盒实测（WSL dash，路径替换到 /tmp）：6 次生成 6 个唯一名、复用/显式指定/6 个
     非法用例全部符合预期、fail 分支 rc=3。**真机未验证（设备当时未连接）**。
   - 顺带修掉两个真实缺陷：`tr -d '-\r\n'` 在 GNU tr 下报错（`-` 必须在 SET 末尾）；
     `grep -cw X /proc/modules || echo 0` 在无匹配时输出两行 `0`（`-c` 已输出计数，
     应去掉 `|| echo 0`）。
   - 另修正一处**错误结论**：devname 丢了并非「只能重启」——`hide_on_load` 只摘
     `module_list` / `/sys/module/<n>`，`/proc/misc` 那一行仍在（§6 实测 `102 z8k2vq`），
     root 可反查、app 域 `open` = EACCES。反查命令写进 `docs/STEALTH-DEPLOY.md` §3.1。

### P2 — 研究性
6. `/proc/modules` 492 条 vs `/sys/module` 605 个子目录的数量落差可被内核级反作弊利用 —— 若要更深隐藏需另做方案（未开始）。
7. 内核内存特征串：`scrub_on_hide` 只清 `struct module.name[56]`，`.modinfo`/`.rodata.str1.1` 全留在 `core_layout`（`name=mstd`、`kallsyms_lookup_name`、`access_remote_vm` 等 13 条）。
   内核级扫描可命中；app 级（ACE/TenSafe）扫的是自己进程地址空间，**不命中**。

---

## 9. 文件地图（工作区）

```
D:\xianmu\nh\android-kernel\
├── HANDOFF.md                    本文件
├── README.md                     项目结构说明
├── src/
│   ├── mstd/                     appmem.c / appmem.h / appmemctl.c / appmemscan.c
│   │   ├── appmem.c.bak-kprobe-20261113    事故版本备份（756 行）
│   │   ├── baseline/             干净基线
│   │   └── DIFF.stealth.patch / VERIFICATION-stealth.txt / ROLLBACK-stealth.sh
│   ├── modhide/                  模块枚举隐藏（+baseline/）
│   ├── mstd-legacy/              旧版
│   └── module-conversion/
├── build/
│   ├── out/peridot-6.1.138-android14-11-a16sdk36/   ★ 主产物目录
│   │   ├── module/ (4)           mstd / modhide / hello / hello_misc
│   │   ├── bin/    (7)           appmemctl / modhidectl / appmemscan / bench / memscan / memtruth / memdump
│   │   ├── sh/     (55)          设备侧脚本（memtool.sh 是前端）
│   │   ├── host/   (10)          主机侧构建/部署脚本
│   │   ├── patches/(2)           modhide-sysfs-restore.patch / modhidectl-detach-recover.patch
│   │   ├── docs/   (7)           STEALTH-DEPLOY.md / SHELL-APP.md / REPORT-appmem-read.md / device.config …
│   │   ├── MANIFEST.md
│   │   └── SHA256SUMS            85 条
│   ├── out/archives/
│   │   ├── dangerous/            ★ mstd-kprobe-CRASHES-354592.ko（勿部署）
│   │   ├── obsolete-univ/        entries=0 的旧方案
│   │   └── fallback-nokprobe/
│   ├── tools/                    verify-out.py / gen-manifest.py / crc-oracle-check.py /
│   │                             statprobe.c / dirp.c / probe_target.c / strip-kprobe.py …
│   ├── artifacts/                boot_kernel.bin(35MB) / init_boot/ / truthcheck/
│   ├── logs/                     kmod-report*.txt / crc-report.txt
│   ├── research/oem/ace/         libtersafe 报告 + ALIGN-mstd-vs-libtersafe.md
│   ├── vmods/                    315 个 vendor .ko（CRC oracle，勿删，76MB）
│   └── refgki/                   GKI 参考模块
└── reports/
```

---

## 10. 新窗口开场建议

直接说「继续 android-kernel 项目，读 HANDOFF.md」，我会：
1. 读 `HANDOFF.md`（本文件）；
2. `adb devices` + `uname -r` + `cat /data/adb/mstd/devname` 确认设备状态
   （名字现在由脚本生成，别再用 `ls /dev/z8k2vq` 判断）；
3. 从 §8 的 P1 开始（P0 已清空）。

如果设备已重启：`/dev/<devname>` 会消失、模块清空，用
`sh /data/adb/mstd/tools/load-stealth.sh` 重新加载即可（约 5 秒）。
state 文件 `/data/adb/mstd/devname` 会保留，重载沿用同一个名字；
要换新名字就先删它（或传位置参数）。

**设备未连接时能做的纯离线工作**（2026-11-14 已全部做完，作为参考）：
清单/文档同步（`gen-manifest.py` + `verify-out.py`）、设备侧脚本的沙盒验证
（WSL 里把 `/data/adb/mstd` 替换成 `/tmp/sbx/mstd` 跑 `dash -n` 与逻辑用例）、
源码阅读与补丁设计。真机相关的一律标 `NOT RUN`。
