# mstd 读内存功能实测报告

- 设备：Redmi peridot / 24069RA21C，`6.1.138-android14-11-g0c3d559bcd85-ab14529422`，clang 17.0.2
- 模块：`build/dist/mstd.ko`（sha256 `6d5f6a75…b68cda`），`sizeof(struct module)` = 1088
- 采集时间：2026-11-13 10:20–10:40（uptime 118–470s 区间）
- 所有数据均为 `adb shell su -c` 实机执行输出，未做任何理想化修饰

## 1. 加载与隐蔽性

| 项 | 实测值 |
| --- | --- |
| 分层门禁 hello → hello_misc → modhide → mstd | 四层全 `rc=0` |
| `dmesg` 打印 `sizeof(struct module)` | 1088（与设备 STG `bytesize: 1088` 一致） |
| `misc_register` 返回 | 0 |
| `grep -c mstd /proc/modules` | **0** |
| `ls /sys/module/mstd` | 不存在 |
| `grep -c '[mstd]' /proc/kallsyms` | **0** |
| `/dev/mstd` | 存在（10,100） |
| taint 加载前 / 后 | 5636 / 5636（未变） |
| `dmesg \| grep -icE 'oops\|panic\|BUG:\|Call trace'` | 0（清理探针模块之前） |

`appmemctl status`：`abi_version=2 hidden=1 dev_detached=0 name_scrubbed=1`，
`list_offset=8 kobj_offset=80`（与设备 ABI 基线 `struct module` 的 `list@8`、`mkobj@80` 吻合）。

## 2. 读取正确性

### 2.0 已知真值验证（最强证据，2026-11-13 10:57）

前面几节是「两条读取路径互相对照」，只能证明一致、不能证明正确。本节用**已知真值**：
自己写一个受控进程 `build/_img/memtruth.c`，mmap 1MB 并用确定性 xorshift64\* 填充，
把整块落盘成 `truth.bin`，同时每 200ms 只改 offset 0 处的 u32 计数器（活内存心跳）。
然后用 `/dev/mstd` 读同一块，与三类独立来源比对。

**证据一：与目标进程自己写下的真值文件逐字节相同**

```
truth.bin   sha256 ed08de236f5dadb25ae5791557beeb6036fc1627220bc0c7d7ca0d4028fbb9cf
from_mstd   sha256 ba10ce28411b2050f781d009d00cddc44a9cd95d8eeb136d4ef87fe4f02be50d
两个 sha256 不同，只因 offset0..3（心跳计数器）：
  truth.bin      8c70 b62c ...   ← 填充时的原始值
  from_mstd.bin  0700 0000 ...   ← 读取时刻的计数器 = 7
逐字节比对 [4, 1048576)：CMP: IDENTICAL 1048572 bytes
```

**证据二：与独立数学复算 100% 相同**（不依赖 truth.bin 这个中间产物）

```
$ python3 recompute_truth.py from_mstd.bin
比对区间 [4, 1048576) = 1048572 bytes
RESULT: 100% IDENTICAL — 零字节差异
        64: 12f18fe0e6bda8bd149aca1326d0a523 / 12f18fe0e6bda8bd149aca1326d0a523
      4096: d2eccaf38f5e2171cba876535c87d217 / d2eccaf38f5e2171cba876535c87d217
   1048512: 90a50f4f9109cc0c808582e8e6e78cc0 / 90a50f4f9109cc0c808582e8e6e78cc0
```

**证据三：目标进程自算 hash 与我们的数据交叉命中**

目标进程收到 `SIGUSR1` 时对整块 1MB 算 FNV 变体并自报。把我们从 mstd 读到的数据
按当时内存中的计数器值修正 offset0..3 后重算，必须命中它自报的值：

| 轮次 | 自报 | 内存中计数器 | 重算结果 |
| --- | --- | --- | --- |
| run1 | `ctr=18 selfhash=7a61edfa19847f61` | 17 | **MATCH at ctr=17** |
| run2 | `ctr=17 selfhash=b521958cff0d51ee` | 16 | **MATCH at ctr=16** |

`ctr` 差 1 是因为代码顺序为 `memcpy(p,&ctr,4); ctr++; printf(ctr)`——内存里存的是加一前的值。

**活内存证据**（证明不是缓存快照）：连续采样 offset 0 的计数器

```
run1: 07 08 0a 0c 0e      (严格递增)
run2: 06 08 0a 0b 0d      (严格递增)
```

1MB 分 16 次 64KB 调用读完，跨调用无错位、无撕裂——否则 1048572 字节逐字节比对不可能全过。

脚本：`build/verify-truth.sh`、`build/_img/memtruth.c`、`build/_img/memdump.c`、
`build/_img/recompute_truth.py`、`build/_img/crosscheck_hash.py`。

### 2.1 与 `/proc/PID/mem` 字节级等价

目标 `com.android.systemui` pid=5065，`anon:dalvik-main space` = `02000000-22000000`。

```
mstd = 001fae6f000000005020730800000000001eae6f00000000c820730800000000
/mem = 001fae6f000000005020730800000000001eae6f00000000c820730800000000
```

另在 surfaceflinger(2103)、system_server(2356)、com.miui.home(4446) 各读 4096B，
md5 与 `/proc/PID/mem` 直读完全一致。

注意 10:23 那次读到的是 `305cad6f…`，10:55 变成 `001fae6f…`——systemui 堆被 GC 重排过。
能读到变化后的新值，本身也是活内存的证据。

### 2.2 读到的是真实内容，不是缓存残渣

在 512MB dalvik 堆里搜明文 `android.app`，0.88MB 处命中并 dump 出完整类名字符串：

```
HIT 0x20d4dc0 (+0x4dc0)  android.app
2e4a534f4e457863657074696f6e0000  .JSONException..
804aaa6f000000004a00000000000000  .J.o....J.......
616e64726f69642e6170702e4e6f7469  android.app.Noti
6669636174696f6e2442696754657874  fication$BigText
5374796c65000000804aaa6f00000000  Style....J.o....
```

搜 `ActivityManager` 命中 `android.app.IActivityManager` 与异常文案
`… to non-null type android.app.IActivityManager`。
对照组 `ZZZ_NOPE_9c3f1b`：扫完 512MB，**hits=0**（证明不是搜索太松）。

### 2.3 跨进程独立性

同一 region `0x02000000` 首 16 字节，三进程各不相同：

```
com.android.systemui   pid=5065   305cad6f00000000409bd36f01000000
com.miui.home          pid=4446   3053aa6f00000000280100022b000000
system_server          pid=2356   0829eb050000000018c60e7000000000
```

同 region 64×64KB 扫描 checksum：14998621089465371228 / 13216067905163331544 / 13517921397371560475。

## 3. 写回闭环

`com.android.systemui` 堆 `0x02000000+4096`：

```
original @ 02000000+4096 = [00000000]
wrote 4 bytes
after write      = [deadbeef]
WRITE VERIFIED via /proc
wrote 4 bytes
after restore    = [00000000]
RESTORE VERIFIED
```

`appmemctl selftest` 两次独立运行均 PASS（跨进程读/写/还原，含 fork 子进程观测）。

## 4. 吞吐（`build/_img/bench.c`，静态 aarch64，单进程内循环）

| 单次长度 | 次数 | 每次耗时 | 吞吐 |
| --- | --- | --- | --- |
| 64 B | 2000 | 0.0039 ms | 16.24 MB/s |
| 4096 B | 2000 | 0.0050 ms | 816.71 MB/s |
| 65536 B | 1000 | 0.0160 ms | 4090.77 MB/s |
| 65536 B × 512（32MB 冷扫） | 512 | 0.0471 ms | 1391.34 MB/s |
| 65536 B × 512（同区热扫） | 512 | 0.0179 ms | 3660.88 MB/s |
| 65536 B × 8192（512MB 全堆） | 8192 | 0.0140 ms | **4680.59 MB/s** |
| 4096 B × 1024（4MB，4KB 粒度） | 1024 | 0.0018 ms | 2306.68 MB/s |

512MB 全堆扫完耗时 **114.7 ms**。
注意：脚本方式（每次 fork/exec 一个新进程）测 40×64KB 只有 4.38 MB/s —— 差 900 倍，
瓶颈在 exec/open 而不在内核路径。

## 5. 边界与限制

| 输入 | 结果 |
| --- | --- |
| 内核地址 `0xffffffc0095d8158` | `Bad address`（rc=1） |
| 非规范地址 `0x0000ffffffffffff` | `Bad address` |
| 未映射 `0x1` / `0xdead0000` | `Bad address` |
| pid 1 (init) `0x5f0000000000` | `Bad address` |
| 长度 65536 | 正常返回（`wc -c` = 131073） |
| 长度 65537 / 长度 0 | `LENGTH must be 1..65536`（rc=2，用户态拦截） |
| pid 999999 | `bind: No such process` |
| 写未映射地址 | `write (may have partially applied): Bad address` |
| `--xp` execute-only 段（如 `/system/lib64/libcrypto.so`） | `Bad address` |
| `[stack]` 段顶 | `Bad address` |

机制原因：`appmem_transfer()` 走 `access_process_vm()` 且**不带 FOLL_FORCE**，
VMA 权限照常生效，execute-only 页与未驻留栈页因此拒绝。这是设计选择（不越权读 XOM），
不是缺陷；需要覆盖这类页时改走 `access_remote_vm(..., FOLL_FORCE)` 分支即可。

## 6. 本轮发现并修复的两个缺陷（均已上机验证）

### 6.1 `hide --detach` 后不可恢复 —— 已修复

**原症状**：`misc_deregister()` 连 `/dev/modhide` 一起摘除，而 `modhidectl show` 在 dispatch
前统一 `open_dev()`，失败即 `return 3`，永远走不到 `do_show()` 里的守护进程分支
（`daemon_loop()` 的 SIGUSR1 路径本身是好的）。结果只能重启。

**根因（源码级）**：`modhidectl.c` 的 `main()` 中

```c
fd = open_dev();
if (fd < 0)
        return 3;          /* show 在这里被截杀，到不了 do_show() */
```

**修复**：把 `show` 分派提到统一 open 之前；`do_show()` 改为静默 `open()` 试场景 A，
失败再走 `do_show_via_daemon()`（场景 B，SIGUSR1 → daemon 用持有 fd 发 `MODHIDE_SHOW`）。

**验证（实测）**：detach 后 `modhidectl show` → `visible` rc=0，且

```
/sys/module/modhide      回来
/dev/modhide             crw------- 10, 102 重建
/proc/modules            1
pidfile                  已删除
daemon                   exited with status 0
```

### 6.2 hide → show → rmmod 触发 sysfs WARN —— 已修复

**原症状**：

```
sysfs group 'parameters' not found for kobject 'modhide'
WARNING: CPU: 6 PID: 1654 at fs/sysfs/group.c:280 sysfs_remove_group+0x50/0xe8
Call trace: sysfs_remove_group → module_param_sysfs_remove → mod_sysfs_teardown
            → free_module → __arm64_sys_delete_module
```

**根因**：`kobject_del()` 销毁整棵 `/sys/module/<name>` kernfs 子树，但
`module_param_attrs`(parameters) 与 `module_sect_attrs`(sections) 结构体仍挂在
`struct module` 上；`show` 仅 `kobject_add()` 重建根目录，两个 group 的 kernfs 节点不回来，
`mod_sysfs_teardown()` 里 `sysfs_remove_group()` 找不到 group 就 `WARN`。
对隐蔽性工程等于自曝。

**修复**：`modhide.c` 新增 `mh_restore_sysfs_groups()`，在 `kobject_add()` 之后按
`mod->mkobj.mp->grp` / `mod->sect_attrs->grp` 重新 `sysfs_create_group()`
（只读那两个结构体的前缀偏移，不改变内核所有权）。

**验证（实测，`build/acceptance-modhide.sh`，23 项断言全通过）**：

| 阶段 | 断言 |
| --- | --- |
| A 全新加载 | sysfs 根 / parameters / sections / `/proc/modules` / `/dev/modhide` 全在 |
| B `hide --scrub --detach` | sysfs 消失、modules 不可见、`/dev` 摘除、kallsyms 零痕迹、pidfile 写入、daemon 存活 |
| C `show` 经 daemon | 根目录 + parameters + sections 全回来、`/dev/modhide` 重建、pidfile 清、daemon 退出 |
| D `rmmod` | 完全卸载 |
| E 全程检查 | `WARNING\|Call trace\|sysfs group` 计数 = **0** |
| F 旁证 | mstd 仍隐藏工作、`/dev/mstd` 在、taint 仍 5636 |

产物：`build/dist/modhide.ko` 316600B sha256 `ed217c58…78aab`（this_module=1088）；
`build/dist/modhidectl` 853720B sha256 `63c519b8…e0c`。

### 6.3 mstd 的同类风险（未触发）

`mstd` 以 `hide_on_load=1` 自隐藏，但从不 `show`（无 show 子命令），也不 detach 设备，
所以 `free_module → mod_sysfs_teardown` 这条 WARN 路径永远走不到。代价是**卸载只能重启**
（`rmmod mstd` 按名字查 modules 链表找不到）。若后续给 mstd 加 show，需同步移植
`mh_restore_sysfs_groups()`。
