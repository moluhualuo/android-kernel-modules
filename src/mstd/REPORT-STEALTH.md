# appmem-module 隐匿化改造报告（stealth build "mstd"）

版本: v2（ABI 2） · 日期: 2026-11-09 · 状态: 源码完成，编译/真机 NOT RUN

## 1. 目标

`appmem` 的 LKM 形态（`appmem-module/`）有两条独立暴露面：

1. **模块本体**：`lsmod`、`/proc/modules`、`/sys/module/appmem`、kallsyms、
   `modinfo`、`rmmod appmem` 全部可见可操作；
2. **设备面**：`/dev/appmem`、`/proc/misc` 中的 `appmem` 名字、
   `/sys/class/misc/appmem`，对任意 app 可读——一个普通应用 `open()` 失败与否
   就能探测出这台设备装了内存读写驱动。

本次改造把 modhide v2 已验证的隐匿机制移植进 `appmem-module`，同时中性化
设备名，使两个问题一并消失。改动后：

- 模块名 `mstd`（Kbuild `mstd-objs := appmem.o`），加载后可通过 `hide_on_load`
  参数或 ioctl 自摘出 `modules` 链表与 sysfs，枚举面全部消失；
- 设备名默认 `/dev/mstd`（`devname` 参数可改，参数本身 `perm 0` 不暴露于
  sysfs），`/proc/misc` 与 `/dev` 中不再有 `appmem` 字样；
- 设备节点可在 bind 成功后自动摘除（`detach_on_bind`）或手动 ioctl 摘除，
  已打开的 fd 继续可用——控制面收进文件描述符，`/dev` 探测归零。

## 2. 设计（复用 modhide v2 机制，含其全部不变式）

### 2.1 锚点定位

- 模块自身：`THIS_MODULE`（编译期常量，不依赖 `find_module`）。
- 链表锚点：遍历 `modules` 链表取相邻 `struct module`，验证
  `node->prev->next == node && node->next->prev == node`（互指自校验），
  再验证邻居 kptr 落在内核文本/数据区间（四架构 `am_is_kernel_ptr`），
  确认拿到的确实是 `modules` 链表本体。
- kobject 锚点：对候选 kobject 验证 `strcmp(kobj->kset->name, "module") == 0`
  （`module_kset` 自 5.7 起未导出，改用 kset 名字判定）。

### 2.2 摘除 / 恢复（module_mutex 临界区内）

摘除（`__am_hide_locked`）：

```
保存 prev/next/parent（kobject_del 会把 parent 清零，必须先存）
list_del(&THIS_MODULE->list)        ← /proc/modules、lsmod、kallsyms 全部消失
kobject_del(&THIS_MODULE->mkobj.kobj) ← /sys/module/mstd 消失
scrub: 把 THIS_MODULE->name 写 0，原名存入 am_saved_name（可恢复）
```

恢复（`__am_show_locked`）：

```
写回 saved_name
kobject_add(kobj, am_saved_parent)  ← -EEXIST 容忍（半态重试安全）
校验邻居: am_saved_prev->next == node && am_saved_next->prev == node
否则拒绝插回（返回 -EAGAIN，链表已被改动，不冒险）
list_add(&node->list, am_saved_prev)  ← 成功后才置 hidden=false
```

半态安全性：`hidden` 保持 `true` 直到 relink 成功——设备先恢复使用不提前
宣称可见。sysfs 恢复但链表未恢复时（kobject_add 成功、邻居校验失败），
重试走 `-EEXIST` 路径继续；两个恢复方向都不会撕裂链表。

### 2.3 并发模型

全部摘/插在 `module_mutex` 临界区内进行，**锁序唯一**：

| 路径 | 加锁方式 |
|---|---|
| init（`load_module` 调用，已持锁） | `am_hide(scrub, true)` → 直接进临界区 |
| exit（`delete_module` 调用，已持锁） | `am_show_on_exit()` → `__am_show_locked(true)` |
| ioctl HIDE/STATUS/DETACH | `am_hide(scrub, false)` → 自取 `module_mutex` |

`am_stealth_mutex` 只串行化 one-shot 状态位（`am_hidden`/`am_dev_detached`/
`am_saved_parent`），不与 `module_mutex` 形成第二锁序：规则是
`module_mutex → am_stealth_mutex` 单向，从不反向嵌套。

### 2.4 设备 detach（one-shot）

`am_detach_device()`：`am_stealth_mutex` 内 check-and-set `am_dev_detached`，
持锁外 `misc_deregister()`（misc_mtx 内部自旋，不在我们的锁内调用）。

- **已打开的 fd 不受影响**：`file->f_op` 与模块引用在 `open()` 时绑定，
  设备节点消失后 ioctl 照常工作——控制面收进 fd，正是预期语义。
- exit 路径：`if (!am_dev_detached) misc_deregister()`——对已脱链的
  `miscdevice` 二次 `list_del` 会 UAF `misc_list`，置位防重。
- 若模块处于 hidden 且设备已 detach，exit 仍能正确自恢复：链表回插不需要
  设备存在；设备不会自动重建（`misc_register` 只在显式 show 流程调用），
  避免暴露面复活。

### 2.5 触发面（三种）

1. **模块参数**：`insmod mstd.ko hide_on_load=1 scrub_on_hide=1 detach_on_bind=1`
   —— 一步到位，加载即隐匿，绑定即摘设备；
2. **ioctl**：`APPMEM_HIDE`（flags 可带 `APPMEM_F_SCRUB_NAME`）、
   `APPMEM_DETACH`、`APPMEM_STATUS`（查询 `hidden/dev_detached/name_scrubbed`）；
3. **bind 钩子**：`detach_on_bind=1` 时第一次 bind 成功即自动 detach——
   面向"挂上就干活"的流程，设备节点存在窗口最小化。

模块参数全部 `perm 0`：不出现在 `/sys/module/mstd/parameters/`，
无法从 sysfs 读出配置特征。

## 3. UAPI 变化（appmem.h，ABI 2）

```c
#define APPMEM_ABI_VERSION 2
/* v1 保留: APPMEM_BIND/READ/WRITE (_IOW('A',0x40..0x42)) 原样 */

struct appmem_ctrl  { uint32_t flags; uint32_t reserved; };
struct appmem_status {
    uint32_t abi_version;     /* 2 */
    uint8_t  hidden;          /* 模块已脱离 modules 链表且 sysfs 已摘 */
    uint8_t  dev_detached;    /* 设备节点已 deregister */
    uint8_t  name_scrubbed;   /* 模块名已清零（原名可恢复） */
    uint8_t  reserved;
    uint32_t list_offset;     /* struct module 中 list 成员偏移（调试用） */
    uint32_t kobj_offset;     /* struct module 中 mkobj.kobj 偏移 */
};

#define APPMEM_DETACH _IOW('A', 0x43, struct appmem_ctrl)
#define APPMEM_HIDE   _IOW('A', 0x44, struct appmem_ctrl)
#define APPMEM_STATUS _IOR('A', 0x45, struct appmem_status)
#define APPMEM_F_SCRUB_NAME 0x0001u
```

用户态 `appmemctl.c` 复用同一头文件，ioctl 号单一来源。

## 4. 用户态用法（appmemctl）

```sh
# 一步隐匿：加载即藏 + 改名 + 绑定即摘设备
insmod mstd.ko hide_on_load=1 scrub_on_hide=1 detach_on_bind=1

# 或常规加载后手动控制（设备名默认 /dev/mstd）
appmemctl status                 # abi_version=2 hidden=0 dev_detached=0 ...
appmemctl hide --scrub           # 摘链表+sysfs，名字清零
appmemctl detach                 # 摘设备节点，fd 继续用
appmemctl -d /dev/mstd 1234 read 0x7f0000000000 16

# 恢复（需要未 scrub，或 scrub 后仍可恢复设备/链表但名字写回空名）
# 注意：scrub 后 show 会写回保存的原名，模块名可完整还原。
appmemctl status
```

退出码：0 成功；2 参数错误；3 open/bind 失败（设备不存在/权限/已 detach
导致无法开新 fd）；4 ioctl 失败。

## 5. 检测面变化

| 检测通道 | 改造前 | 改造后 |
|---|---|---|
| `/proc/modules`、lsmod | `appmem 16384 ...` | 消失（list_del） |
| `/sys/module/appmem` | 存在 | 消失（kobject_del） |
| kallsyms (`grep appmem`) | `appmem_init` 等符号可见 | 消失（不在链表即不参与 kallsyms 模块段） |
| modinfo / rmmod | 正常 | `modinfo: ERROR: Module mstd not found` |
| `/dev/appmem` | 明文特征 | `/dev/mstd`（可再被 detach 摘除） |
| `/proc/misc` | `appmem` 行 | `mstd` 行（detach 后消失） |
| `/sys/class/misc/appmem` | 存在 | 不存在 |
| dmesg 加载日志 | `appmem: loading...`（旧名是 init 前打印） | 加载后 `dmesg -c` 清除；`hide_on_load` 下窗口极短 |
| `/proc/vmallocinfo` | 模块 vmalloc 区间可见 | 仍可见（无法归属到模块名），与 modhide 同界 |

## 6. 已知边界（与 modhide 相同的对抗上界）

1. **vmallocinfo 区间**：模块代码仍在 vmalloc 区，`/proc/vmallocinfo` 能看到
   一段 `vmalloc_exec`/`module_alloc` 调用者区间——只是无法关联到模块名。
2. **内存扫描**：`struct module` 内存体本身可被内核态扫描器按模式找到；
   链表摘除不擦除内存。数量比对（扫描计数 vs 链表计数）可暴露"有隐藏模块"。
3. **dmesg 历史行**：无选择性删除 API，只能流程级 `dmesg -c`。
4. **TracerPid**：appmem 走内核态 `access_remote_vm`，目标进程
   `/proc/self/status` 的 TracerPid 保持 0（无 ptrace attach）。

## 7. 验证

- 源码契约：`verify_source.py` **37 项全 PASS**（含 2 项结构性），
  覆盖：锚点自校验、kset 名判定（6.1: `kset->kobj.name`）、parent 保存、邻居校验、锁序三路径、
  one-shot detach、exit 防二次 deregister、权限链（CAP_SYS_PTRACE +
  am_mm_access 每次复查 + 无 FOLL_FORCE）、UAPI ABI 2、模块/描述/设备名中性化、
  运行期符号解析（module_mutex / mm_access / access_remote_vm 经 kprobe
  kallsyms_lookup_name，数据面缺失时 transfer 返回 -ENOENT）。
- 编译：**已通过**（GKI 6.1.138 + clang 21.1.8），产物 `mstd.ko` 336312 B，
  vermagic `6.1.138 SMP preempt mod_unload modversions aarch64`，
  `__versions` 2368 B（~37 CRC，真实 Module.symvers 生成），
  未定义符号全部由本树导出（check-ko.sh 审计通过）。
  编译期修了三处：`struct kset` 无 `name` 成员（改 `kset->kobj.name`）、
  `module_mutex` 未导出（改运行期 kprobe 解析）、`mm_access`/`access_remote_vm`
  未导出（同套 kprobe 解析，见 §8.1）。
- 真机 Stage B：**NOT RUN**（无设备）。上机与 12 通道采集见
  `build/deploy-and-probe.sh` / `build/hide_probe.sh`。

## 8. 文件清单（v2）

| 文件 | 变化 |
|---|---|
| `appmem.c` | 全量重写：隐匿块 + detach + 参数 + 中性化描述 |
| `appmem.h` | ABI 2：ctrl/status 结构 + 3 个控制 ioctl + F_SCRUB_NAME |
| `appmemctl.c` | `-d` 选项 + hide/detach/status 子命令 |
| `Kbuild` | `mstd.o`（模块名中性化） |
| `Kconfig` | 描述更新（不泄露用途） |
| `verify_source.py` | 37 项契约检查（v2.2） |
| `baseline/` | v1 原件 + SHA256SUMS（回滚基线） |

### 8.1 GKI 6.1 编译适配（与 modhide 同一套修法）

| 阻断 | 修法 |
|---|---|
| `error: no member named 'name' in 'struct kset'` | `kobj->kset->kobj.name`（6.1 起 kset 名字挂在 kobj 上）|
| `error: use of undeclared identifier 'module_mutex'` | `am_resolve_module_mutex()`：`register_kprobe("kallsyms_lookup_name")` 取地址 → `lookup("module_mutex")`；指针为 NULL 时 hide/show 返回 `-ENOENT`，`hide_on_load` 直接回滚拒绝 |
| `mh_device`/`appmem_device` 先用后定义 | 文件前部 `static struct miscdevice appmem_device;` 前向声明 |

`insmod` 与隐藏前后对比：**NOT RUN**（无设备）。

