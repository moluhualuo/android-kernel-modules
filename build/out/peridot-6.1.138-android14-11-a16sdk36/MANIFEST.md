# peridot-6.1.138-android14-11-a16sdk36

## 平台真值（全部来自设备实测）

| 项 | 值 | 来源 |
| --- | --- | --- |
| 设备代号 | `peridot` | `getprop ro.product.device` |
| 型号 | `24069RA21C`（Redmi Turbo 3） | `getprop ro.product.model` |
| 内核完整版本 | `6.1.138-android14-11-g0c3d559bcd85-ab14529422` | `uname -r` |
| KMI 分支 | `android14-11` | `uname -r` 内嵌字段，决定 ABI |
| Android | `16` / SDK `36` | `getprop ro.build.version.release` / `.sdk` |
| 系统 | `OS3.0.303.0.WNPCNXM` | `getprop ro.build.version.incremental` |
| 架构 / 页 | `aarch64` / 4 KiB | `uname -m` / `getconf PAGESIZE` |
| 编译机 clang | 17.0.2 | `/proc/version` |

> `android14-11` 是 **KMI 代号**，不是设备 Android 版本。设备跑 Android 16，
> 内核却仍在 `android14-11` 这条 GKI 线上——所以目录名把两个都写进去。

## 内核模块 `module/`

| 文件 | 大小 | this_module | __versions | license | sha256[:16] |
| --- | --- | --- | --- | --- | --- |
| `hello` | 132,840 | **1088** | 2 | GPL | `e61eda58d24d22b9` |
| `hello_misc` | 248,728 | **1088** | 6 | GPL | `c67813c3de50f959` |
| `modhide` | 316,600 | **1088** | 26 | GPL | `ed217c586e89731f` |
| `mstd` | 342,712 | **1088** | 37 | GPL | `fe76c7c4f0b8d079` |

`this_module` = `.gnu.linkonce.this_module` 段大小，即编译期 `sizeof(struct module)`。
设备 ABI 基线 `android/abi_gki_aarch64.stg` 为 **1088**；编译树缺
`CONFIG_DEBUG_INFO_BTF_MODULES` 时会得到 1024，装得进内核但访问
`exit`/`refcnt` 等尾部字段会踩错内存。

vermagic（四个模块相同）：

```
6.1.138-android14-11-g0c3d559bcd85-ab14529422 SMP preempt mod_unload modversions aarch64
```

带 `__versions` 时内核走 `same_magic(a,b,true)` 跳过版本前缀、只比特性位，
但 CRC 必须逐条匹配；`__versions` 为空则整串比较，本平台会拒。

## 用户态二进制 `bin/`

| 文件 | 大小 | 架构 | sha256[:16] |
| --- | --- | --- | --- |
| `appmemctl-6.1.138-android14-11-a16sdk36` | 782,712 | aarch64 static | `2ec1789697c71faa` |
| `appmemscan-6.1.138-android14-11-a16sdk36` | 846,128 | aarch64 static | `36efb54aed07479d` |
| `bench-6.1.138-android14-11-a16sdk36` | 709,576 | aarch64 static | `c512ced46b6f212f` |
| `memdump-6.1.138-android14-11-a16sdk36` | 709,392 | aarch64 static | `c57d5c3e4c0753c9` |
| `memscan-6.1.138-android14-11-a16sdk36` | 709,696 | aarch64 static | `8190bd90c6e853de` |
| `memtruth-6.1.138-android14-11-a16sdk36` | 709,984 | aarch64 static | `a0277ee275b99321` |
| `modhidectl-6.1.138-android14-11-a16sdk36` | 853,720 | aarch64 static | `63c519b8040ba64d` |

`appmemctl` / `modhidectl` / `appmemscan` 是功能 CLI；
`bench` / `memscan` / `memtruth` / `memdump` 是测量工具（吞吐、扫描、
已知真值比对、整块 dump），只有 `install --all` 才推。

## 设备侧脚本 `sh/`（55 个）

```
acceptance-appmem.sh
acceptance-modhide.sh
check-state.sh
cleanup-probe.sh
cleanup-truth.sh
deploy-and-probe.sh
deploy-file.sh
detect-read.sh
detect-surface.sh
dmesg-464.sh
dmesg-check.sh
edge.sh
final-check.sh
final-state.sh
func-test.sh
gate-ladder.sh
hide_probe.sh
install-6.1.138-android14-11-a16sdk36.sh
install-device-6.1.138-android14-11-a16sdk36.sh
load-safe.sh
load-stealth.sh
manual-check.sh
memtool.sh
probe-state.sh
query-platform.sh
read-bench.sh
read-cmp.sh
read-deep.sh
read-deep2.sh
recover-old-modhide.sh
relocate-tools.sh
run-bench.sh
run-memscan.sh
run-probe.sh
run-scan.sh
run-scan2.sh
scan.sh
scanr.sh
seg-test.sh
soak-stealth.sh
test-arith.sh
test-arith2.sh
test-cmp.sh
test-memtool-live.sh
test-modhide-fix.sh
try-sizes.sh
unload-all.sh
usage.sh
verify-detach-recover.sh
verify-group-real.sh
verify-live.sh
verify-on-device.sh
verify-stealth.sh
verify-sysfs-fix.sh
verify-truth.sh
```

## 主机侧脚本 `host/`（10 个）

```
align-crc.py
build-gki-modules.sh
check-ko.sh
deploy-and-probe.sh
package-dist.sh
probe-bg.sh
rebuild-all.sh
scan-xom.sh
single-load.sh
verify-on-device.sh
```

## 源码补丁 `patches/`

- `modhide-sysfs-restore.patch`
- `modhidectl-detach-recover.patch`

## 文档 `docs/`

- `OEM-KERNEL-SOURCES.md`
- `README.md`
- `REPORT-appmem-read.md`
- `SHELL-APP.md`
- `STEALTH-DEPLOY.md`
- `VIVO-IQOO-KERNEL-SOURCES.md`
- `device.config`

## 本轮新增（2026-11-13 stealth 部署组）

设备侧脚本 `sh/`：

| 脚本 | 作用 |
| --- | --- |
| `load-stealth.sh` | **正式加载入口**：`hide_on_load=1 scrub_on_hide=1 devname=<随机串>` |
| `verify-stealth.sh` | app 视角可达性一次性验证 + 清空 `/data/local/tmp` |
| `soak-stealth.sh` | 连续 5 轮操作 + 收尾清理（证明不是一次性可用）|
| `relocate-tools.sh` | 工具从 `/data/local/tmp` 搬到 `/data/adb/mstd/tools`：只重写文本文件的路径、`chmod 700`、递归 `chcon u:object_r:adb_data_file:s0` |
| `deploy-file.sh` | root 侧 `cp` + `chown/chmod` + 标签修正，避开 app 可读的 `shell_data_file` 目录 |
| `run-probe.sh` | app 视角完整输出采集（stat 探针 + 目录枚举）|
| `load-safe.sh` | **仅对照留档**：不注入任何 `kprobe`/`hide_paths` 的安全加载变体，不要用于生产 |

主机侧探针源码（编译产物在 `build/tools/`，不随本目录分发）：

- `build/tools/statprobe.c` → `statprobe-aarch64`：以 `--uid 10123 --con u:r:untrusted_app:s0` 模拟 app 域做 stat/access/open 三态探测
- `build/tools/dirp.c` → `dirp-aarch64`：同域 `opendir` 枚举探针（证明 `/sys/class/misc`、`/dev` 列不出来）

文档 `docs/STEALTH-DEPLOY.md`：三条路线对照（A 名字可猜 / B detach 一次性 / **C 随机名采用**）、
app 视角实测表、`devname=z8k2vq` 的边界（知道真名可 stat、`open` 仍 EACCES）、卸载只能重启。

`mstd.ko` 本轮重编为 342,712 B / `sha256 fe76c7c4f0b8d079…`（旧版 338,568 B / `6d5f6a75680d75df…`）。

## 自检

```bash
# 四步质量门（清单哈希 / this_module / vermagic / 架构 / 脚本语法）
wsl -- bash -lc 'cd /mnt/d/xianmu/nh/android-kernel && python3 build/tools/verify-out.py'
```

本文件与 `SHA256SUMS` 均由 `build/tools/gen-manifest.py` 从目录自身扫描生成；
文件增删后重跑该脚本即可，不要手改清单。

## 用法（正式路线：stealth 部署）

```bash
# 1) PC 侧：把 .ko 与工具推到 root-only 目录（/data/adb/mstd，app 域零 allow）
ADB=/mnt/e/platform-tools/adb.exe ./sh/install-6.1.138-android14-11-a16sdk36.sh

# 2) 设备侧：搬运 + 文本路径重写 + chmod 700 + chcon（/data/local/tmp 清空）
su -c 'sh /data/adb/mstd/tools/relocate-tools.sh'

# 3) 正式加载：随机 devname + hide_on_load + scrub_on_hide，勿加 detach_on_bind
su -c 'sh /data/adb/mstd/tools/load-stealth.sh'

# 4) 自检
su -c '/data/adb/mstd/tools/appmemctl -d /dev/<devname> status'
```

`/data/local/tmp` 的 SELinux 标签是 `shell_data_file`，对 `untrusted_app_all` 全放行，
libtersafe/ACE 也把它列在可疑位置上——所以该目录**必须保持为空**，
正式部署只走 `/data/adb/mstd`。

`sh/install-6.1.138-android14-11-a16sdk36.sh` 与 `sh/install-device-6.1.138-android14-11-a16sdk36.sh`
是通用推送脚本（推 `/data/local/tmp` 并建短名链接），**只用于 L0/L1 门禁阶梯实验**
（`hello` / `hello_misc`），不要用于正式部署。

内核不看 `.ko` 文件名，只读模块内 `name` 字段——改名不影响 `insmod`/`rmmod`。
短名链接只为兼容仍按 `mstd.ko` / `appmemctl` 硬编码的既有脚本。

