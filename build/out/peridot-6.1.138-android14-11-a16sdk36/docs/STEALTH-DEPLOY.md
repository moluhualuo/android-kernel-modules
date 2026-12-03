# 部署与隐身配置（真机实测）

设备：peridot / Redmi Turbo 3，`6.1.138-android14-11-g0c3d559bcd85-ab14529422`，
KernelSU root（`u:r:ksu:s0`）。

## 1. 结论先行

**不用 kprobe、不用 detach，靠「随机设备名 + hide_on_load」就能让 app 完全看不见模块。**

原因是一条实测的 SELinux 事实：app 域对 `/sys/class/misc`、`/dev`、`/proc/misc`
全部 `opendir` = EACCES，**列不出目录内容**，只能按已知名字去 `stat`。
所以只要设备名不可猜，就没有可达路径。

## 2. 三条被验证过的路线

| 方案 | 设备可见性 | 数据面 | 结论 |
|---|---|---|---|
| A. `hide_on_load` + 名字 `mstd` | `/sys/class/misc/mstd` stat OK | 长期可用 | app 猜得到名字 → 暴露 |
| B. `hide_on_load` + `detach_on_bind=1` | 四面全 ENOENT | **一次性**：detach 后任何进程都 open 不到，只能重启 | 隐身但报废 |
| C. `hide_on_load` + 随机 `devname` | 真名 stat OK，但**列不出来** | 长期可用 | **采用** |

## 3. 正式加载命令

正式入口是脚本，devname 由它生成并落盘：

```sh
su -c 'sh /data/adb/mstd/tools/load-stealth.sh'
```

脚本内部实际发出的命令（手工等价）：

```sh
insmod /data/adb/mstd/mstd.ko \
       hide_on_load=1 \
       scrub_on_hide=1 \
       devname=<随机串>
```

### 3.1 devname 的生成与保存

| 来源 | 规则 |
|---|---|
| 位置参数 | `sh load-stealth.sh <name>` —— 复用已加载的名字 |
| `/data/adb/mstd/devname` | 上次生成的名字，`0600 root:root`、`chcon u:object_r:adb_data_file:s0` |
| 自动生成 | `/proc/sys/kernel/random/uuid` 去横线取 8 位 hex；无该文件时 `printf 'k%04x%04x' $RANDOM $RANDOM` |

校验：`6..16` 位 `[a-z0-9_]`，且不得含 `mstd` / `modhide`（含了等于自曝）。
生成逻辑只在 state 缺失时触发，所以同一台机器反复加载稳定复用同一个名字。

早期手工固定用 `z8k2vq`（本文实测记录就是那个名字），现在默认每次新装都是新值。
`appmemctl` / `verify-stealth.sh` / `soak-stealth.sh` 全部从 state 文件取名，
也可以显式传参覆盖；CLI 手工调用用 `-d /dev/$(cat /data/adb/mstd/devname)`。

**state 丢了不等于名字丢了**：`hide_on_load` 摘的是 `module_list` / `/sys/module/<n>`，
`/proc/misc` 里那一行仍然保留（§6 实测 `proc_misc: 102 z8k2vq`），而 app 域
`open("/proc/misc")` = EACCES、`opendir("/sys/class/misc")` = EACCES。
所以 root 能反查、app 不能——这就是本方案赖以成立的那条不对称：

```sh
# root 侧反查（misc 主设备号 10，名字是我们生成的 [a-z0-9_]{6,16}）
cat /proc/misc | awk 'NR>1 && length($2)>=6 && length($2)<=16 && $2 ~ /^[a-z0-9_]+$/ {print $2}' \
  | grep -vxE 'binder|hwbinder|vndbinder|ashmem|binderfs|fuse|uhid|rfkill'
# 查到后：sh load-stealth.sh <name>
```

**不要**加 `detach_on_bind=1`：那会让模块变成一次性，第一次 `APPMEM_BIND` 后
`misc_deregister()` 摘掉设备节点，之后连 root 自己都 open 不到，只能重启清理。

**不要**加任何 `kprobe` / `hide_paths`：`vfs_statx` 是全系统 `stat` 咽喉，
kretprobe 每次调用都走异常陷入，`maxactive=64` 在系统级并发下瞬间耗尽，
`system_server` 卡死 watchdog → 硬重启（2026-11-13 实测事故）。
且入口处 `x1` 可能是 `ERR_PTR`（`fs/stat.c:217` 的函数自己第一件事就是 `IS_ERR(filename)`），
直接解引用必 Oops。该实现已从源码移除（备份 `src/mstd/appmem.c.bak-kprobe-20261113`）。

## 4. 部署布局

```
/data/adb/mstd/                     drwx------ root:root  u:object_r:adb_data_file:s0
├── mstd.ko                         0600 root:root      342712 B
└── tools/                          drwx------ root:root  u:object_r:adb_data_file:s0
    ├── appmemctl                   0700
    ├── statprobe                   0700   可达性探针
    ├── dirp                        0700   目录枚举探针
    └── ...（其余验收脚本）
```

`/data/local/tmp` **保持为空**。所有工具与 .ko 都从那里搬走了，
搬运用 `sh/relocate-tools.sh`（含文本文件路径重写、`chmod 700`、
递归 `chcon u:object_r:adb_data_file:s0`）。

## 5. app 视角实测表

测试条件：`statprobe --uid 10123 --con u:r:untrusted_app:s0`
（先 `setresuid` 再 `setcon`；反过来会因丢 `CAP_SETUID` 失败）。

| 目标 | stat | access | open | 判定 |
|---|---|---|---|---|
| `/dev/mstd` | ENOENT | ENOENT | ENOENT | 干净 |
| `/sys/class/misc/mstd` | ENOENT | ENOENT | ENOENT | 干净 |
| `/sys/devices/virtual/misc/mstd` | ENOENT | ENOENT | ENOENT | 干净 |
| `/proc/modules` | EACCES | OK | EACCES | 读不到 |
| `/proc/misc` | EACCES | OK | EACCES | 读不到 |
| `/proc/sys/kernel/tainted` | EACCES | OK | EACCES | 读不到 |
| `/proc/vmstat` | EACCES | OK | EACCES | 读不到 |
| `/data/adb` | EACCES | OK | EACCES | 路径走不通 |
| `/data/adb/mstd/*` | EACCES | EACCES | EACCES | 完全挡死 |
| `/data/local/tmp/*`（20 个硬编码名） | 全 ENOENT | — | — | hits = 0 |
| `opendir /sys/class/misc` | — | — | — | **EACCES 列不出** |
| `opendir /dev` | — | — | — | **EACCES 列不出** |
| `opendir /proc` | OK（102 条） | — | — | 无 mstd/z8k2vq |
| `/sys/class/misc/z8k2vq`（真名） | **OK** | OK | EACCES | 唯一残留 |

最后一行是本方案的边界：**知道真名就 stat 得到**（SELinux 并不挡这个 stat，
只是 `open` 给 EACCES）。防线是「不可枚举 + 名字不可猜」，
所以 `devname` 必须是随机串，且不能出现在任何可被 app 读到的地方。

## 6. root 侧实测

```
dev_node : crw------- 1 root root 10, 102 /dev/z8k2vq
sys_class: /sys/class/misc/z8k2vq
proc_misc: 102 z8k2vq
modules  : 0            (hide_on_load 已摘除)
sysmod   : absent       (kobject_del 已销毁)
kallsyms : 0            (无 [z8k2vq])
taint    : 5636         (与基线一致，未新增)
```

数据面（连续 5 轮 + selftest）：

```
round 1..5: 8804e46f000000003029bb0848000002   (system_server 堆，稳定一致)
BASELINE: 0x11223344 -> MODIFIED: 0xaabbccdd -> ROLLBACK: 0x11223344  PASS
```

稳定性：`oops | panic | BUG: | Call trace` 计数 = **0**。

## 7. 卸载

`hide_on_load=1` 把模块从 `module_list` 摘掉了，`delete_module` 按名字查链表
找不到 → `rmmod` 报 "No such file or directory"（不是故障，是设计结果）。

当前版本**没有 show 子命令**（`mstd` 的 `am_show_on_exit()` 只在 exit 里调）。
所以卸载方式只有：**重启**。模块没有任何自启配置，重启即彻底清除。

若将来要给 mstd 加 `show`，必须同步移植 modhide 的
`mh_restore_sysfs_groups()`（见 `patches/modhide-sysfs-restore.patch`），
否则 `rmmod` 时 `mod_sysfs_teardown()` 会因为 `parameters` / `sections`
两个 group 的 kernfs 节点不存在而 WARN。
