# GKI 6.1.138 构建产物（mstd + modhide）· peridot

设备 `peridot` / Redmi Turbo 3 / `24069RA21C`，运行内核
`6.1.138-android14-11-g0c3d559bcd85-ab14529422`（Android 16 / SDK 36，
HyperOS `OS3.0.303.0.WNPCNXM`，KernelSU root）。
本文档针对**本产物目录**（`../`），清单与哈希以 `../MANIFEST.md` / `../SHA256SUMS` 为准。

## 1. 产物

| 路径 | 类型 | 说明 |
|------|------|------|
| `../module/mstd-*.ko` | arm64 LKM 342,712 B | 跨进程读写 + 自隐藏，`this_module=1088`，`sha256 fe76c7c4…` |
| `../module/modhide-*.ko` | arm64 LKM 316,600 B | 模块枚举隐藏（hide/show 可逆），`sha256 ed217c58…` |
| `../module/hello*.ko` | arm64 LKM | 加载门禁阶梯 L0/L1 探针（`sizeof(struct module)` / misc 结构体尺寸）|
| `../bin/appmemctl-*` | arm64 静态 ELF | mstd 控制端（status/selftest/bind/read/write/dump/hide/detach）|
| `../bin/modhidectl-*` | arm64 静态 ELF | modhide 控制端（status/hide/show/detach）|
| `../bin/{bench,memscan,memtruth,memdump,appmemscan}-*` | arm64 静态 ELF | 测量与批量读工具（吞吐 / 扫描 / 真值比对 / 整块 dump）|
| `../sh/` | 55 个设备侧脚本 | `memtool.sh` 是前端；`load-stealth.sh` 是正式加载入口 |
| `../host/` | 10 个主机侧脚本 | 构建、CRC 对齐、打包、部署 |
| `../patches/` | 2 个源码补丁 | `modhide-sysfs-restore` / `modhidectl-detach-recover` |
| `../docs/` | 7 份文档 | 含 `STEALTH-DEPLOY.md`（隐身部署与暴露面）|

`SHA256SUMS` 由 `build/tools/gen-manifest.py` 从本目录自身扫描生成（85 → 86 条，
含 `sh/load-safe.sh`），`build/tools/verify-out.py` 做四步质量门的存在性/格式复核。
四个 `.ko` 全部 `this_module=1088`、vermagic 与设备逐字节相同、`license=GPL`。

## 2. 构建环境（本机实测）

| 项 | 值 |
|----|----|
| 宿主 | WSL2，Ubuntu 26.04，8 核 |
| 编译器 | `Ubuntu clang version 21.1.8` + `Ubuntu LLD 21.1.8`（`LLVM=1`）|
| 交叉 gcc（用户态工具）| `aarch64-linux-gnu-gcc 15.2.0`，`-static` |
| 内核树 | `/root/kbuild/gki-6.1.138`（aosp-mirror/kernel_common，`android14-6.1.138_r00`，HEAD `489454659`）|
| vmlinux / symvers | `vmlinux` 326,500,304 B；`Module.symvers` 911,638 B（`CONFIG_MODVERSIONS` 下加载必需）|
| 配置 | `make ARCH=arm64 LLVM=1 gki_defconfig` + `WERROR=n`；`CONFIG_DEBUG_INFO_BTF=y`（`.config:7272`）与 **`CONFIG_DEBUG_INFO_BTF_MODULES=y`**（`.config:7276`），两者在 `include/generated/autoconf.h:2061` / `:2162` 已确认落到生成头 |
| 模块 M= 目录 | `/root/build/appmem`（→ mstd.ko 342,712 B）、`/root/build/modhide`（→ modhide.ko 316,600 B）、`/root/build/hello` |

`DEBUG_INFO_BTF` / `WERROR` 不影响 vermagic（vermagic 只由版本号、`LOCALVERSION`、
SMP/PREEMPT/MODULE_UNLOAD/MODVERSIONS 这些配置项与架构拼接而成），但
**会影响符号 CRC**——CRC 由 genksyms 从类型签名算出，任何改变结构体布局的配置
或编译器差异都会改变它。详见第 8 节。

`CONFIG_DEBUG_INFO_BTF_MODULES` 是**另一件事，而且比 CRC 更隐蔽**：它决定
`include/linux/module.h` 里是否声明 `btf_data_size` / `btf_data` 两个成员，
从而决定 `sizeof(struct module)` 是 1088 还是 1024。设备是 **1088**。
缺这一项时 vermagic 与 CRC 都能"看起来正确"，但 `bpf_raw_events` 之后
所有字段（`jump_entries`、`core_layout`、`exit`、`android_kabi_reserved*`）
整体前移 16 字节，加载后内核按 1088 解释同一块内存——直接踩坏模块链表。
注意它和 `DEBUG_INFO_BTF` 取什么值无关：字段照常声明，只是 `btf_data` 为空，
内核不会因此拒绝。详见 8.8。

## 8. 符号 CRC 对齐（真机加载的决定性前置）

### 8.1 报错长什么样

```
insmod: failed to load mstd.ko: Exec format error
dmesg: mstd: disagrees about version of symbol module_layout
       mstd: Unknown symbol module_layout (err -22)
```

`Exec format error` 是用户态 insmod 对 `-ENOEXEC` 的翻译，真正的信息只在 dmesg 里。
一个符号一个符号地报，修完一个才暴露下一个，所以必须一次性全量对齐。

### 8.2 为什么会不一致

`__versions` 段里每条 64 字节（`struct modversion_info { unsigned long crc; char name[56]; }`），
CRC 由 genksyms 根据符号的 C 类型签名计算。实测规律（3711 个设备真值符号校验过）：

| 签名形态 | CRC 是否随编译器/配置变化 | 例子 |
|----------|--------------------------|------|
| 纯指针 / 标量 | **不变** | `capable` `memcpy` `mutex_lock` `kfree` `strcmp` `_printk` `__kmalloc` |
| 按值传结构体、或含结构体成员 | **必变** | `kmalloc_trace` `misc_register` `kobject_add` `param_ops_charp` `find_get_pid` |

本机是 clang 21.1.8，设备内核是 Android clang 17.0.2（`CONFIG_CLANG_VERSION=170002`），
两者结构体布局存在细微差异，于是结构体型符号全部错位。
**逐项修改 .config 无法消除**——编译器版本本身就写在 CRC 的输入里。

### 8.3 对齐方法：用设备自己的模块当 oracle

设备上每个已安装的厂商/GKI 模块，其 `__versions` 段就是它构建时的内核导出表，
CRC 与设备内核完全一致。汇总几百个模块即可覆盖绝大多数导出符号。

```bash
# 1) 从设备批量取出模块（必须用 exec-out 取裸流；adb shell | gzip 会损坏数据）
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'
adb exec-out "su -c 'cd /vendor/lib/modules && tar cf - *.ko'" > vendor-mods.tar
tar xf vendor-mods.tar -C vmods          # 约 315 个 .ko

# 2) 对齐（自动备份 Module.symvers，写 crc-report.txt）
python3 align-crc.py --oracle-dir vmods \
        --tree /root/kbuild/gki-6.1.138 \
        --ko module/mstd-6.1.138-android14-11-a16sdk36.ko \
             module/modhide-6.1.138-android14-11-a16sdk36.ko

# 3) 重编两模块并校验
make ARCH=arm64 LLVM=1 M=/root/build/modhide modules
make ARCH=arm64 LLVM=1 M=/root/build/appmem CONFIG_APPMEM_DEBUG=m modules
```

`align-crc.py` 会打印逐符号三态：`OK` / `CRC-DIFF` / `NO-REF`（设备侧无人引用，
无法从 oracle 反推）。`NO-REF` 通常是纯指针型签名，按 8.2 的规律大概率正确，
但必须由真机 `insmod` 实证。

### 8.4 oracle 的覆盖边界

- 只覆盖「设备上有模块引用过的符号」。纯内核内部调用、厂商模块没用过的导出符号拿不到真值。
- 冲突符号（不同模块给出的 CRC 不一致，通常来自不同内核版本残留）会被跳过并在报告里计数。
- 即使 100% 对齐，也不代表 `struct module` 布局一致——`module_layout` 那条本身就是布局指纹，
  它对齐了说明布局差异已被消除到可接受范围。

### 8.5 关键陷阱清单

| 陷阱 | 后果 | 正确做法 |
|------|------|----------|
| `make vmlinux` 后直接用 | 没有 `Module.symvers`，`__versions` 空/假 | `cp vmlinux.symvers Module.symvers`，或跑完整 `make modules` |
| 改 `LOCALVERSION` 后直接 `make M=...` | vermagic 仍是旧串（外部模块路径不走 prepare 链） | 先 `make ARCH=arm64 LLVM=1 prepare`，看到 `UPD include/generated/utsrelease.h` |
| 手写 `Module.symvers` 行 | `FATAL: modpost: parse error in symbol dump file` | 每行恰好 4 个 tab（5 个字段，namespace 可为空）|
| 用 `adb shell ... \| gzip` 取大文件 | 数据静默损坏 | `adb exec-out` |
| `readelf -S` 取 section size | `$6` 是文件偏移，不是 size | `readelf -S -W` |
| `.ko` 只在设备端报 Exec format error | 误以为是架构问题 | 看 dmesg，真实原因永远是 CRC/符号/vermagic |

### 8.6 Windows adb 版本冲突（本机已修）

Windows 的 PATH 合并顺序是 **Machine PATH + User PATH**，`C:\Windows` 属于 Machine 段，
必然排在 `E:\platform-tools` 之前 —— 所以即使把 platform-tools 加进用户 PATH，
命令行拿到的仍是 `C:\Windows\adb.exe`（1.0.32，2014 年版，无 `pair` 子命令、不支持
Android 11+ 无线调试的 TLS 配对）。典型故障链：

```
adb connect <ip>:<port>  →  显示 offline
真因：老 server(1.0.32) 占着 5037，新 client(1.0.41) 一调用就把它杀掉重启，
      手机侧 TLS 连接被打断，于是永远停在 offline。
```

`C:\Windows\adb.exe` 改名需要管理员，因此用三处**免管理员**覆盖（均已落地并实测）：

| 入口 | 机制 | 文件 / 注册表 | 验证 |
|------|------|---------------|------|
| PowerShell 5.1 | 函数优先于 PATH 查找 | `Documents\WindowsPowerShell\Microsoft.PowerShell_profile.ps1` | `Get-Command adb` → `CommandType: Function` |
| CMD | `AutoRun` 里前置 PATH | `HKCU\Software\Microsoft\Command Processor\AutoRun` = `set "PATH=E:\platform-tools;%PATH%" & doskey adb=...` | `cmd /c "adb version"` → 1.0.41 |
| Git Bash | PATH 前置 | `~/.bashrc` | `command -v adb` → `/e/platform-tools/adb` |

PowerShell profile 必须存成 **UTF-8 with BOM**：PS 5.1 按 ANSI(GBK) 读取无 BOM 的
UTF-8 文件，中文注释会被解坏并把下一行吞进注释（表现为 `UnexpectedToken: }`）。
直接用 ASCII 注释最省事。

彻底根治（需管理员，可选）：

```powershell
# 管理员 PowerShell
Rename-Item C:\Windows\adb.exe adb.exe.old
```

### 8.7 无线调试配对流程（Android 11+）

重启手机后**无线调试不会自动恢复**，配对信息一般保留但端口会变：

```bash
export ADB="E:/platform-tools/adb.exe"
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'
"$ADB" mdns services          # 看 _adb-tls-pairing 与 _adb-tls-connect 两个端口
echo '<6位配对码>' | "$ADB" pair 192.168.31.175:<PAIRING_PORT>
"$ADB" connect 192.168.31.175:<CONNECT_PORT>
```

首次配对成功后 `~/.android/adbkey` 与手机端公钥绑定，之后同一台机器只需 `connect`。

## 3. 一条命令重建

```bash
# 首次：内核树要先出 Module.symvers（CONFIG_MODVERSIONS 下加载必需）
cd /root/kbuild/gki-6.1.138 && make ARCH=arm64 LLVM=1 -j$(nproc) vmlinux

# 之后：对齐设备 vermagic 并编译两个模块
./build-gki-modules.sh -k /root/kbuild/gki-6.1.138 -r "$(adb shell uname -r | tr -d '\r')"
```

`-r` 传设备 `uname -r` 原文；脚本把它拆成 `LOCALVERSION` 重配并重编，
保证 vermagic 逐字节一致。不传 `-r` 时产物 vermagic 是 `6.1.138 SMP preempt mod_unload modversions aarch64`，
只在设备 `uname -r` 恰好等于 `6.1.138` 时能加载。

## 4. 上机（当前正式方式：stealth 部署，`/data/adb/mstd`）

`/data/local/tmp` 已**刻意清空**——它的 SELinux 标签 `shell_data_file` 对
`untrusted_app_all` 全放行，libtersafe/ACE 把该目录列在可疑位置上。
所有 `.ko` 与工具搬进 `/data/adb/mstd`（`adb_data_file` + `drwx------ root root`，
app 域零 allow）。搬运与标签修正由 `sh/relocate-tools.sh` 完成。

```bash
ADB=E:/platform-tools/adb.exe        # 设备侧脚本在 sh/
$ADB push build/out/peridot-*/module/*.ko /data/adb/mstd/     # 经 root 落到 0600
$ADB shell su -c 'sh /data/adb/mstd/tools/load-stealth.sh'    # 见 ../sh/load-stealth.sh
```

`load-stealth.sh` 实际发出的加载命令（方案 C，唯一采用）：

```sh
insmod /data/adb/mstd/mstd.ko hide_on_load=1 scrub_on_hide=1 devname=<随机串>
```

`devname` 由脚本生成并落盘，不再手工写死：

| 来源 | 规则 |
|---|---|
| 位置参数 | `sh load-stealth.sh <name>`，用于复用旧名 |
| `/data/adb/mstd/devname` | 上次生成的名字，`0600 root:root` + `chcon u:object_r:adb_data_file:s0` |
| 自动生成 | `/proc/sys/kernel/random/uuid` 去横线取 8 位 hex（3.4e9 空间）；无该文件时退回 `printf 'k%04x%04x' $RANDOM $RANDOM` |

合法性校验：`6..16` 位 `[a-z0-9_]`，且不得含 `mstd` / `modhide` 子串。
早期实测用的固定名是 `z8k2vq`，现在默认每次新装都是新名字。
state 丢失时 root 仍可从 `/proc/misc` 反查（app 域 `open` 该文件 = EACCES），
命令见 `STEALTH-DEPLOY.md` §3.1。

**不加** `detach_on_bind=1`
（一次性自杀：`misc_deregister()` 摘节点后连 root 都 open 不到），
**不加** 任何 `kprobe` / `hide_paths`（`vfs_statx` 事故，见 §8 与
`src/mstd/appmem.c.bak-kprobe-20261113`）。

设备侧自检与长期验证：

```bash
adb shell su -c 'sh /data/adb/mstd/tools/verify-stealth.sh'   # app 视角可达性 + 清空 tmp
adb shell su -c 'sh /data/adb/mstd/tools/soak-stealth.sh'     # 5 轮操作 + 收尾清理
adb shell su -c '/data/adb/mstd/tools/appmemctl -d /dev/$(cat /data/adb/mstd/devname) status'
```

`modhide` 的 hide/show 可逆（`show` 走 daemon 恢复分支），所以卸载顺序是
先 `modhidectl show` 再 `rmmod modhide`；`mstd` 自隐藏后 `delete_module`
按名字查不到 → **只能重启**（无自启配置，重启即净）。详见 `STEALTH-DEPLOY.md`。

## 5. 加载失败对照表

| 设备报错 | 原因 | 处理 |
|----------|------|------|
| `version magic '6.1.138 SMP ...' should be '<设备串>'` | vermagic 不一致 | 用 `-r "$(adb shell uname -r)"` 重编 |
| `disagrees about version of symbol module_layout` | `__versions` 无真实 CRC | 先在**同源同配置**内核树跑完整 `make vmlinux`，再重编模块 |
| `Unknown symbol xxx (err -2)` | 符号不在该内核导出表 | 用设备对应的内核源码/`Module.symvers` 重编 |
| `Permission denied`（`-EACCES`） | GKI 符号保护（`CONFIG_MODULE_SIG_PROTECT`）| 只使用 GKI 导出符号；本模块已满足 |
| `Required key not available`（`-EKEYREJECTED`）| 内核 `MODULE_SIG_FORCE=y` | GKI 默认不是这样（`SIG_PROTECT` 下 `sig_enforce` 恒 false）；自定义内核需自行签名 |
| `Operation not permitted` | 非 root / SELinux 拦截 | `su -c`，必要时 `setenforce 0`（测试机）|

## 6. 内核侧改动摘要（v2.1）

1. `module_mutex` 未导出 → `register_kprobe("kallsyms_lookup_name")` 取地址后运行期解析指针；
   解析失败一律 `-ENOENT` 拒绝隐藏（不无锁改链表，也不把自己锁死）。
2. `struct kset` 在 6.1 无 `name` 成员 → 判定改用 `kset->kobj.name`。
3. 设备对象前向声明，供 hide/show 提前引用。

详见 `src/modhide/REPORT.md` §12 与 `src/mstd/REPORT-STEALTH.md` §8.1（工作区路径）。

### 8.8 设备 ABI 真值（peridot，实测，优先级高于本机任何假设）

**2026-11-13 实机复核**：设备当前 `uname -r` = `6.1.138-android14-11-g0c3d559bcd85-ab14529422`，
clang 17.0.2，与本仓库编译树**同源同版本**，vermagic 逐字节相同。
下文表格来自早前对 `LUN4_init_boot_a.img` 的分析（那份 init_boot 是另一套内核，
vermagic 为 `6.1.166-dirty`），**`struct module` = 1088 与 `module_layout` = `0xea759d7f`
两项结论在 6.1.138 上同样成立**，已由实机加载验证（§7.1）。

来源是设备自己的 `init_boot` 分区：`LUN4_init_boot_a.img` → LZ4 legacy ramdisk →
cpio → `kernelsu.ko`。**报 `uname -r` 不如读这个**，因为 KernelSU 是直接对着设备
内核 ABI 编的。

| 项 | 值 | 证据 |
|----|----|------|
| 机型 | Redmi Turbo 3 / peridot / 24069RA21C | `system/etc/ramdisk/build.prop` |
| 系统（镜像内） | HyperOS `OS3.0.303.0.WNPCNXM`（`UKQ1.240624.001`）| 同上 |
| 镜像内 `kernelsu.ko` vermagic | `6.1.166-dirty` + ` SMP preempt mod_unload modversions aarch64` | `kernelsu.ko` 的 `.modinfo` |
| **设备当前运行内核** | **`6.1.138-android14-11-g0c3d559bcd85-ab14529422`** | `uname -r`（2026-11-13 实测，唯一 ABI 依据）|
| Android / SDK（当前） | 16 / 36 | `getprop ro.build.version.release` / `.sdk` |
| `struct module` | **1088 字节 / 70 成员**，ark4@1024 | `android/abi_gki_aarch64.stg`（id `0x06df9791`，bytesize 1088）；315 个 vendor `.ko` 与 4 个自建 `.ko` 全部 0x440 |
| `module_layout` CRC | **`0xea759d7f`** | 315 个 vendor `.ko` 的 `__versions`（零分歧）+ boot.img `__kcrctab` 回搜命中 |
| vendor 分区模块 | `6.1.68-android14-11-maybe-dirty` | `/vendor/lib/modules/*.ko` |

> 该 `init_boot` 镜像里的 `kernelsu.ko` 是 `6.1.166-dirty`，与设备现跑内核
> **不是同一套**：它只能提供「`struct module` = 1088 / `module_layout` = `0xea759d7f`」
> 这两个跨版本稳定的 ABI 事实。判定加载是否通过，一律以 `uname -r` 的 6.1.138 为准。

`6.1.68` 是厂商当年编 vendor 模块时用的版本，**不是运行内核**；
`device.config` 标题里的 6.1.138 与 §8.8 早前把 6.1.166 当运行内核的记录，
都是历史误记，不能当 ABI 依据。

加载判定只有两条路径：

- **带 `__versions`**（`module/mstd-*.ko` 37 条、`module/modhide-*.ko` 26 条）：
  `same_magic(..., has_crcs=true)` 跳过 vermagic 前缀，只比特性尾 → 前缀是 `6.1.138-...`
  也照样过；但每个 CRC 必须等于设备值。
- **`__versions` 为空**（已废弃的 `-univ` 产物，现归档在
  `build/out/archives/obsolete-univ/`）：整串比较，`6.1.138-...` ≠ `6.1.166-dirty ...`
  → **必然被拒**，不要推到设备上。若要走无 CRC 路线，vermagic 必须整串改成
  `6.1.166-dirty SMP preempt mod_unload modversions aarch64`（长度变化需重排 `.modinfo`）。

`build-gki-modules.sh` 现在 `--enable DEBUG_INFO_BTF_MODULES`，并在末尾断言
`this_module == 0x440`，不满足直接 `exit 1`——这个错编译期能挡，设备上挡不住。

自查命令（Windows 侧即可，不需要设备）：

```bash
wsl -- bash -lc "python3 /mnt/d/xianmu/nh/android-kernel/build/tools/verify_dist.py"
```

### 8.9 boot.img 反向验证（设备内核本体，最强证据）

`LUN4_boot_a.img`（96MB，`sha256:dfb05e46…`）→ boot header v4 → **offset `0x1000`
起是 raw arm64 `Image`**：`ARMd` magic 落在 `0x1038`（= 0x1000 + 0x38，标准 Image
头位置），`PE\0\0` 在 `0x1040`（EFI stub），`kernel_size = 0x21caa00`（35 432 960
字节），`text_offset = 0`，`ramdisk_size = 0`（Android 13+ 用 init_boot）。分区尾部是
AVB footer（`AVBf`）。解出的镜像：`build/artifacts/boot_kernel.bin`（35,432,960 B）。

`Image` 里 `__kcrctab` 是**明文 u32 数组**，不必解析 kallsyms：拿模块 `__versions`
里的 CRC 直接去搜即可。

**实测（mstd.ko 37 条 + modhide.ko 25 条，共 62 条）：每条都在镜像中命中，
且每条恰好出现 1 次，0 缺失。**

| 符号 | 模块里的值 | 在 Image 中命中 | 位置 |
|------|-----------|----------------|------|
| `module_layout` | `0xea759d7f` | 1 | `0x160b9a8` |
| `register_kprobe` | `0x0472cf3b` | 1 | `0x161058c` |
| `unregister_kprobe` | `0xeb78b1ed` | 1 | `0x1611324` |
| `misc_register` | `0x06987aeb` | 1 | — |

最后一行是关键对照：**树自算的 `misc_register` CRC 是 `0x9452cfee`，它在这个镜像里
一次都不出现**。而模块里用的是 oracle 抄写后的 `0x06987aeb`，命中。这既证明
`align-crc.py` 那一步不是多余的，也证明"CRC 全部命中"不是搜索太松造成的假阳性。

`register_kprobe` / `unregister_kprobe` 是设备 315 个 vendor 模块从未引用过、因而
没有 oracle 的两条，现在由内核本体直接确认。此前准备的
`build/out/archives/fallback-nokprobe/*-nokprobe-*.ko`（把这两条的名字抹空以绕开
CRC 校验）因此不再需要，保留仅作应急。

脚本：`build/tools/unpack_boot.py`（解 boot header 与 kernel）、
`build/tools/verify_against_image.py`（逐条 CRC 回搜）、
`build/tools/search_crc.py`（单值定位 + 上下文 dump）。

## 7. 实机验证结果（2026-11-13，已完成）

设备：peridot / Redmi Turbo 3，`e6f3db70`，KernelSU 提供 root（`u:r:ksu:s0`）。

```
uname -r  = 6.1.138-android14-11-g0c3d559bcd85-ab14529422
/proc/version = ... clang version 17.0.2 ... #1 SMP PREEMPT Wed Dec 3 02:05:30 UTC 2025
selinux   = Enforcing
sig_enforce 参数不存在（签名不拦）
modules_disabled = 0，已有 493 个模块
tainted   = 5636（系统自身基线，加载前后未变）
```

**vermagic 与设备逐字节相同** —— 这棵树就是设备内核的同源构建。

### 7.1 分层加载（`gate-ladder.sh`，四层全过）

```
L0 hello        rc=0   probe-hello: init, sizeof(struct module)=1088
L1 hello_misc   rc=0   misc_register ret=0, sizeof(miscdevice)=80 sizeof(kobject)=96 sizeof(kset)=160
L2 modhide      rc=0
L3 mstd         rc=0   (hide_on_load=1 scrub_on_hide=1 devname=mstd)
```

`sizeof(struct module)=1088` 是**运行期打印**，与设备 ABI 一致。

### 7.2 自隐藏（mstd）

```
grep -c mstd /proc/modules      = 0
lsmod | grep mstd               = (空)
ls /sys/module/mstd             = No such file or directory
ls -l /dev/mstd                 = crw------- root root 10, 100
appmemctl -d /dev/mstd status   = abi_version=2 hidden=1 dev_detached=0 name_scrubbed=1
                                  list_offset=8 kobj_offset=80
grep -c '[mstd]' /proc/kallsyms = 0
```

`list_offset=8` / `kobj_offset=80` 与设备 `struct module` 布局（STG：`list@8`、`mkobj@80`）吻合。
设备节点保留，通信正常：**隐藏的是内核对模块的可见性，不是功能**。

### 7.3 modhide 的 hide / show 双向

```
hide 前  lsmod → modhide 24576 0        /sys/module/modhide 存在
hide 后  lsmod → (空)                   /sys/module/modhide 消失   /dev/modhide 保留
         status → hidden=1 name_scrubbed=0
show 后  lsmod → modhide 24576 0        /sys/module/modhide 恢复
         status → hidden=0
```

hide/show 可逆，且 `list_del`/`list_add` 走的是 `am_saved_prev`，邻居校验失败会返回 `-EAGAIN` 保持隐藏态，不会半恢复。

### 7.4 跨进程读写（mstd selftest）

```
BASELINE: pid=13854 address=0x7fe4075d98 value=0x11223344
MODIFIED: child observed=0xaabbccdd
ROLLBACK: child observed=0x11223344
PASS: cross-process read/write/restore
```

真读到子进程内存、真改写、真恢复。

### 7.5 kprobe 路径验证

modhide 的 hide/show 依赖 `register_kprobe("kallsyms_lookup_name")` 取地址（`module_mutex` 未导出）。
这一路径跑通，等价于确认：

- `register_kprobe` / `unregister_kprobe` 的 CRC 在设备上正确（`0x0472cf3b` / `0xeb78b1ed`）
- 两个符号在设备内核可解析（`_EXPORT_SYMBOL_GPL`，在 `abi_gki_aarch64.stg` 内）
- 未被 GKI protected export 拦截

### 7.6 卸载

```
rmmod modhide     rc=0   dmesg: exit 正常
rmmod hello_misc  rc=0
rmmod hello       rc=0
rmmod mstd        rc=1   "No such file or directory"
```

`mstd` 用 `hide_on_load=1` 把自己从 `module_list` 摘掉，`delete_module` 按名字查链表找不到它，
于是 `exit` 永远不会被调用 —— **自隐藏后只能靠重启卸载**。这是设计结果，不是故障。
需要可卸载的自隐场景时，加载时不要带 `hide_on_load=1`，改为需要时 `appmemctl hide`，
再 `appmemctl` 没有 `show`，所以 modhide 的 `hide/show` 才是可逆的那一套。

### 7.7 一个被修掉的陷阱：只删 `.ko` 不删 `.o`

第一次上机时 `hello` 打印 `sizeof(struct module)=1024`，而 `readelf` 显示 `.gnu.linkonce.this_module`
是 `0x440`。同一个 `.ko` 里两个布局：`hello.o` 是 12:17 用旧 `.config` 编的（1024），
`hello.mod.o` 是 12:19 改完 `.config` 后重编的（1088）。kbuild 没有因为 `.config` 变化重编 `.o`。

`modhide.o`、`appmem.o` 同样是 11-11 的陈旧产物。**必须 `rm -f *.o` 全量重编**，
见 `rebuild-all.sh`。mstd 侥幸没出事，是因为它只用 `list`(8)、`name`(24)、`mkobj`(80) 这些
落在 `bpf_raw_events`(832) 之前的字段，偏移在两套布局里相同；一旦用到 `exit`(968 vs 984)
或 `refcnt`(976 vs 992) 就会踩错内存。

### 7.8 两个隐蔽性缺陷（10:50 修复并验收，23/23 全绿）

**缺陷一：`hide --detach` 之后无法恢复。**
`misc_deregister()` 把 `/dev/modhide` 一起摘了，而 `modhidectl` 在 `main()` 里
统一 `open_dev()`，失败即 `return 3`，`show` 永远到不了 `do_show()` 的守护分支。
修复：`show` 分派提到统一 open 之前，`do_show()` 静默试 open 后回落到
`do_show_via_daemon()`（SIGUSR1 → daemon 用持有 fd 发 `MODHIDE_SHOW`）。
补丁 `patches/modhidectl-detach-recover.patch`。

**缺陷二：hide → show → rmmod 触发 sysfs WARN（隐蔽性自曝）。**

```
sysfs group 'parameters' not found for kobject 'modhide'
WARNING: CPU: 6 PID: 1654 at fs/sysfs/group.c:280 sysfs_remove_group+0x50/0xe8
Call trace: sysfs_remove_group → module_param_sysfs_remove → mod_sysfs_teardown
            → free_module → __arm64_sys_delete_module
```

`kobject_del()` 销毁整棵 `/sys/module/<name>` kernfs 子树，但 `module_param_attrs`(parameters)
与 `module_sect_attrs`(sections) 结构体仍挂在 `struct module` 上；`show` 只 `kobject_add()`
重建根目录，两个 group 的 kernfs 节点回不来。修复：`modhide.c` 加
`mh_restore_sysfs_groups()`，`kobject_add()` 之后按 `mp->grp` / `sect_attrs->grp`
重新 `sysfs_create_group()`。补丁 `patches/modhide-sysfs-restore.patch`。

验收脚本 `acceptance-modhide.sh`：A 全新加载 → B `hide --scrub --detach` →
C `show` 经 daemon → D `rmmod` → E 全程 `WARNING|Call trace|sysfs group` 计数 = 0 →
F 旁证 mstd 仍隐藏工作、taint 仍 5636。

产物（2026-11-13 16:49 重编，`this_module` 全部 1088、vermagic 与设备逐字节相同）：

```
modhide.ko   316600B  sha256 ed217c586e89731fca2ec2d243aa609f772cda1c77d88dc542bd3197d9b78aab  this_module=1088
modhidectl   853720B  sha256 63c519b8040ba64d13b438da73fe6e1e9b5b9c4bb13b61284331516a86077e0c
mstd.ko      342712B  sha256 fe76c7c4f0b8d079d490e5c67126be1e6d284d639b9b5dffa720c229e7aaa04f  this_module=1088
appmemctl    782712B  sha256 2ec1789697c71faa665a780c90ecabf4a1a1a1b5b05f5b5d0505503f861ae39d
```

`mstd.ko` 的 342,712 B 版本即 `hide_on_load` / `scrub_on_hide` / `devname`
三项 stealth 参数齐备的那一版（旧版 338,568 B / `6d5f6a75…` 不含这三个参数入口）。

`mstd` 不走这条 WARN 路径（自隐藏后从不 show，也不 detach 设备），代价是卸载只能重启；
若以后给它加 show，需同样移植 `mh_restore_sysfs_groups()`。

## 8. 未执行项（NOT RUN）

- 12 通道 before/after 对比：`hide_probe.sh` 已就绪，接上设备一条命令出表。
- 重启存活：模块不持久，重启即无（无自动加载机制）。
- 目标机若换内核版本，CRC 需重新用该机 `Module.symvers` 或 `boot.img` 回搜对齐。
