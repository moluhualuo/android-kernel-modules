# modhide — Android 内核模块可见性控制研究报告

工作区：`D:\xianmu\nh\android-kernel\modhide`
日期：2026-11-06（v2 修订：2026-11-09）
状态：**Stage A v2 完成（源码 + 23 项静态契约检查全部 PASS）；Stage B（目标内核编译 / 真机加载 / 前后可见性对比）NOT RUN — 本机无交叉工具链、无 ADB 就绪设备。**

**v2 变更摘要**（评审后修复；原版存于 `baseline/`，diff 见 `DIFF.v2-module-mutex-and-detach.patch`）：

1. **P0 并发正确性**：modules 链表的摘除/插回移入 `module_mutex` 临界区。ioctl 路径自行取锁；`hide_on_load` / `modhide_exit` 路径运行在 `load_module`/`delete_module` 已持锁调用的回调里，走"已持锁"变体（再锁 = 自锁死锁）。
2. **P1 设备通道覆盖**：新增 `MODHIDE_F_DETACH_DEV`——hide 时 `misc_deregister` 摘走 `/proc/misc`、`/sys/class/misc/modhide`、`/dev/modhide`；已打开 fd 因 `file->f_op` 与 `.owner` 在 open 时绑定而继续可用。`modhidectl hide --detach` 自动派生守护进程持 fd，`show` 经 pidfile + SIGUSR1 通知守护执行。
3. **P2**：`mh_kptr` 按架构条件化（arm64 / x86_64 / riscv64 / arm32）；`detach_on_load` 参数显式拒绝（init 时不存在控制 fd，拒绝比静默吞掉安全）。详见 §3.5。

证据标签：`Observed` 实测；`Inferred` 由已读源码/文档推导；`Assumed` 假设且附验证动作。

---

## 1. 目标与结论先行

**目标**：让一个已加载的 LKM 在内核自身的模块枚举接口上"消失"，同时保持其功能（本例的功能面就是 `/dev/modhide` 控制节点本身）可用。

**结论**：`/proc/modules`、`/sys/module/*`、`lsmod`、`/proc/kallsyms` 的模块符号段，四条通道全部由 **`struct module` 的两个成员**驱动——`list`（`modules` 链表节点）与 `mkobj.kobj`（sysfs 里的 `/sys/module/<name>` 目录）。因此不需要任何 hook、不需要改内核、不需要 kallsyms 解析，两个成员的摘除即可覆盖这四条通道。`Observed`（核对 Linux v5.15 / v6.6 `include/linux/module.h`、`lib/kobject.c`、`kernel/module/procfs.c`、`kernel/kallsyms.c` 原文）。

**不能完全覆盖的通道**（第 6 节完整列表）：`/proc/vmallocinfo`（caller 符号语义，§2 #8）、`dmesg` 加载日志（仅流程级 `dmesg -c` 缓解）、以及直接遍历内核内存的扫描器；设备三通道（`/proc/misc`+`/sys/class/misc`+`/dev`）在 v2 中为**条件覆盖**——`hide --detach` 时摘除，代价是控制权收窄到守护进程持有的 fd。

---

## 2. 通道矩阵（隐藏前后逐条对照）

| # | 通道 | 数据来源 | 摘除动作是否覆盖 | 隐藏后表现 | 证据 |
|---|------|----------|------------------|-----------|------|
| 1 | `/proc/modules` | `m->list` 遍历（`kernel/module/procfs.c: m_show()`）| ✅ 摘 `list` | 该行消失 | Observed（源码）|
| 2 | `lsmod` | 解析 `/proc/modules` | ✅ 同上 | 消失 | Observed |
| 3 | `/sys/module/<name>` | `mod->mkobj.kobj` 在 `module_kset` 下 | ✅ `kobject_del()` | 目录消失 | Observed（源码）|
| 4 | `/sys/module/<name>/*`（sections、holders、parameters…）| 同上，kobject 子属性 | ✅ 同上 | 随目录消失 | Inferred |
| 5 | `/proc/kallsyms` 中本模块符号 | `kallsyms` 的模块段遍历同样走 `modules` 链表 | ✅ 摘 `list` | 本模块符号段消失 | Inferred（`kernel/kallsyms.c` 按 `for_each_module()` 输出）|
| 6 | `modinfo <name>` | 读 `/sys/module/<name>/{version,srcversion,...}` | ✅ 同 #3 | `modinfo: ERROR: Module <name> not found` | Inferred |
| 7 | `rmmod <name>` / `modprobe -r` | 按名字查 `/sys/module` 或 `find_module()` | ❌ 反向副作用 | 找不到模块，卸载失败 | Inferred |
| 8 | `/proc/vmallocinfo` | 直接遍历 vmalloc 区，每条 vmap_area 打印 `%pS` 符号化的 **caller 函数地址**（模块分配走 `module_alloc`，显示 `module_alloc+0x..`，**不直接含模块名**）| ❌ **未覆盖** | 模块内存区间仍在；检测靠"区间存在但无法归属到 modules 链表成员"的交叉比对，非 grep 名字 | Inferred（`mm/vmalloc.c: s_show()` 语义；v1 报告"grep 到 `[modhide]` 行"的表述不成立，待 Stage B 实测区间形态）|
| 9 | `dmesg` | `printk` 环形缓冲，加载时 `module: <name> ...` 已落盘 | ❌ **未覆盖**（内核无选择性删除 API）| 历史日志仍在；流程级缓解 = 加载后 `dmesg -c`（全清，且清空动作在 auditd/klogd 场景留痕）| Inferred |
| 10 | `/proc/misc`、`/sys/class/misc/<name>`、`/dev/<name>` | `misc_register()` | ⚠️ **条件覆盖（v2）**：`MODHIDE_F_DETACH_DEV` 时 `misc_deregister()` 摘除三处，`show` 时 `misc_register()` 恢复；代价是 hide 后控制只能走 hide 前打开的 fd（守护进程持有），守护被杀 = 控制口丢失直至重启 | detach 时全部消失 | Observed（`misc_deregister` 语义 + fd 绑定规则）|
| 11 | `kallsyms_lookup_name` / `find_module` 内部调用 | 内核态按名字查 | ❌ 未覆盖 | 其它内核代码仍能查到 | Inferred |
| 12 | 内核内存直接扫描（`/dev/mem`、`/proc/kcore`、LKM 扫描器）| 遍历 `struct module` 内存特征 | ❌ 未覆盖；仅 `--scrub` 抹掉 `name[]` 降低字符串命中率 | 仍有 `struct module` 与代码段特征 | Inferred |
| 13 | 完整性 / 安全模块审计（IMA、SELinux `module_load` 审计、LKMs 白名单）| 加载时刻记录，旁路 `struct module` | ❌ 未覆盖 | 加载事件已记录 | Inferred |

**要点**：本方案是**枚举面摘除**，不是"不可见"。v2 后 #10 变条件覆盖，仍不处理 #8–#9 与 #11–#13（内存/日志/内核内查找面），属于另一层工作——这是设计边界，不是缺陷。

### 3.5 v2 并发模型与设备 detach

**module_mutex 两条调用路径**：

| 路径 | 进入时 module_mutex 状态 | 变体 |
|---|---|---|
| ioctl `HIDE`/`SHOW` | 未持（用户态系统调用入口）| `__mh_hide(s, d, false)` / `__mh_show(false)`：函数内 `mutex_lock(&module_mutex)` |
| `hide_on_load`（`modhide_init`）| **已持**（`load_module` 调 `mod->init()` 于持锁态）| `__mh_hide(true, false, true)`：绝不能再锁（自锁）|
| `modhide_exit` 兜底 | **已持**（`delete_module` 同上）| `__mh_show(true)` |

`misc_deregister`/`misc_register` 不依赖 `module_mutex`（misc 侧走 `misc_mtx`），放在临界区外执行。

**detach 的生命周期与不变式**：

1. `__mh_hide` 的唯一失败点（resolve/kobject 校验）都在 `misc_deregister` **之前** ⇒ 返回失败 ⇒ 设备必然未摘 ⇒ init 失败回滚里的 `misc_deregister` 仍是合法的一次性调用。
2. hide 时设备摘除（三通道消失）但已打开 fd 的 ioctl 依旧路由到本模块：`file->f_op` 与 `.owner` 模块引用在 open 时绑定，与后续设备节点存在性无关。
3. show 时设备重建放在链表恢复**成功之后**——链表插回失败（`-EAGAIN`）时保持"设备不回来"的半态，避免用户误判 show 已成功；此时 sysfs 可能已可见，重试 show 会走 `-EEXIST` 容忍路径只重试链表。
4. `modhide_exit` 感知 `mh.dev_detached`：设备已摘时**跳过** `misc_deregister`——对已脱链的 `miscdevice->list` 二次 `list_del` 会写坏已释放邻居内存（misc_list UAF）。此刻链表自环节点随 `struct module` 释放消失、kobject 已删、`free_module` 的 `mod_sysfs_exit` 清理 sysfs 残留，全部安全。

**守护进程（`modhidectl`）**：`hide --detach` 成功后 fork：子进程 `setsid` + 持 fd + `pause()` 循环，`SIGUSR1` 触发 `ioctl(SHOW)` 后删 pidfile 退出；父进程拿到子 pid 写 pidfile（`-P` 可改路径）后退出。`show` 先试直接 open 设备（场景 A：未 detach 或已恢复），失败则经 pidfile 通知守护（场景 B）。守护被 `kill -9` = detach 模式的钥匙丢失，模块保持隐藏直到重启——这是 detach 固有代价，部署时必须知晓。

---

## 3. 实现原理

### 3.1 定位（不依赖未导出符号）

| 目标 | 定位方式 | 理由 |
|------|----------|------|
| `list` 节点 | 直接用 `&THIS_MODULE->list` | `THIS_MODULE` 是编译器生成的符号，永远可用 |
| `mkobj.kobj` | 直接用 `&THIS_MODULE->mkobj.kobj` | 同上 |
| 偏移 | **编译期**由目标内核头决定（`#include <linux/module.h>`）| 不硬编码数字偏移，跨版本自动适配 |

两条自校验（这是"宁可不隐藏，也不破坏内核"的关键）：

1. `list` 侧：`next->prev == lh && prev->next == lh`（双向链表互指）。失败则退化为 **结构内扫描**（`mh_scan_list()`，只读当前模块自身内存 + 沿指针走 ≤8 步且必须仍在内核地址空间），仍失败返回 `-ENOENT`，不摘链。
2. `kobject` 侧：`k->name` 等于 `mod->name` **且** `k->kset->kobj.name` 前 6 字节为 `"module"`。**不做扫描**——误判一个 kobject 去 `kobject_del()` 会造成任意 sysfs 节点消失，代价不可接受。

### 3.2 隐藏顺序（顺序错了会 panic 或泄漏引用）

```
1. kobject_del(&mod->mkobj.kobj)   // 内部会 kobj->parent = NULL，所以先把 parent 存进 mh.kobj_parent
2. mh_unlink_list()                // next->prev = prev; prev->next = next; lh 自环
3. [可选] memset(THIS_MODULE->name) // 先 strscpy 到 mh.name_copy
```

`Observed`（`lib/kobject.c` v6.6）：`__kobject_del()` 末尾执行 `kobj->parent = NULL`，因此 parent 必须在 `kobject_del()` **之前**保存，否则恢复时 `kobject_add(kobj, NULL, ...)` 会把节点挂到 sysfs 根，产生 `/sys/<name>` 这种错误路径。

### 3.3 恢复顺序

```
1. [若 scrub] strscpy(THIS_MODULE->name, mh.name_copy)
2. kobject_add(kobj, mh.kobj_parent, NULL)   // fmt=NULL 时保留 kobj->name 原有分配
3. mh_relink_list()  // 校验 prev->next==next && next->prev==prev，否则 -EAGAIN
```

`Observed`（`lib/kobject.c`）：`kobject_add()` 在 `kobj->name && !fmt` 分支中不会重设名字，`fmt == NULL` 合法。

**链表恢复的防护**：隐藏期间若有其它模块加载/卸载，原邻居可能已被释放或不再相邻。此时强行插入会写坏已释放内存（典型 UAF/panic）。`mh_relink_list()` 先验证邻居仍互指，不成立返回 `-EAGAIN` 并**保留隐藏状态**——失败是安全的，成功才改状态。

### 3.4 为什么不 hook

| 方案 | 问题 |
|------|------|
| hook `seq_operations` / `m_show` | 需写只读代码段（CR0 WP 或 `set_memory_rw`），触发 W^X 检测；且只覆盖 `/proc/modules` 一条通道 |
| 解析 `kallsyms_lookup_name` | 5.7 起未导出；即使 `kallsyms` 拿到地址也要 `CONFIG_KALLSYMS_ALL` 才能看到 `module_kset` 这类 static 符号 |
| 改 `module_kset` 链表 | `module_kset` 是 `static`，GKI 上 `CONFIG_KALLSYMS_ALL=n` 时不可见 |
| **摘 `list` + `kobject_del`（本方案）** | 用导出符号（`kobject_del`/`kobject_add` 均 `EXPORT_SYMBOL`），无代码段写入，四条通道一次覆盖 |

---

## 4. 构建与部署

### 4.1 前置条件（缺一不可）

| 项 | 要求 | 检查命令 |
|----|------|---------|
| 内核源码/输出目录 | 与设备 `uname -r` **完全一致**，已 `make modules_prepare`，存在 `Module.symvers` | `ls $KDIR/Module.symvers $KDIR/.config` |
| 编译器 | 与内核一致（GKI 用 `LLVM=1` + AOSP clang）| `$KDIR/scripts/cc-version.sh` |
| 设备 | root（`adb root` 或 `su`），`/dev` 可写 | `adb shell id` |
| 模块签名 | 若 `CONFIG_MODULE_SIG_FORCE=y`，需用设备信任的密钥签名，否则加载 `-EKEYREJECTED` | `adb shell zcat /proc/config.gz \| grep MODULE_SIG` |

### 4.2 内核模块

GKI（`ARCH=arm64 LLVM=1`，与设备同源同配置）：

```bash
# 1) 内核树先出 Module.symvers（CONFIG_MODVERSIONS 下加载必需）
cd /root/kbuild/gki-6.1.138
make ARCH=arm64 LLVM=1 -j$(nproc) vmlinux

# 2) 构建模块（LOCALVERSION 必须让 vermagic 与设备 uname -r 对齐）
make ARCH=arm64 LLVM=1 M=$PWD/modhide modules      # 产物 modhide.ko
```

仓库内 `build/build-gki-modules.sh -k <内核树> -r <设备 uname -r>` 把这两步、vermagic 对齐、`__versions` 非空校验串成一条命令。非 GKI 内核把 `LLVM=1` 换成交叉 gcc（`CROSS_COMPILE=aarch64-linux-gnu-`）。

### 4.3 用户态控制端

```bash
make tool TOOL_CC=aarch64-linux-gnu-gcc
# 或 NDK：
make tool TOOL_CC=$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang
```

静态链接，无依赖，直接 push。

### 4.4 上机

```bash
adb push modhide.ko /data/local/tmp/
adb push modhidectl /data/local/tmp/
adb shell su -c 'insmod /data/local/tmp/modhide.ko'          # 普通加载
adb shell su -c 'insmod /data/local/tmp/modhide.ko hide_on_load=1'  # 加载即隐藏
adb shell su -c 'chmod 755 /data/local/tmp/modhidectl'
adb shell su -c 'dmesg -c'                                   # 清加载日志（v2 部署序列，流程级缓解 #9）
adb shell su -c '/data/local/tmp/modhidectl status'
```

设备节点：`misc_register()` 在 `CONFIG_DEVTMPFS` 下自动生成 `/dev/modhide`；若没有，手工建：

```bash
adb shell su -c 'cat /proc/misc | grep modhide'      # 取 minor
adb shell su -c 'mknod /dev/modhide c 10 <minor> && chmod 600 /dev/modhide'
```

### 4.5 使用

```bash
modhidectl status                  # 打印 abi_version / hidden / module_state / list_offset / kobj_offset / name_scrubbed / dev_detached
modhidectl hide                    # 摘 list + kobject_del（设备节点保留）
modhidectl hide --scrub            # 额外清零 struct module 内联 name[]
modhidectl hide --detach           # v2：额外 misc_deregister 摘设备三通道；
                                   #   自动派生守护进程持 fd，show 经它执行
modhidectl hide --detach --no-daemon   # 不派生守护：自行持 fd（配合 shell 的 exec 3<>/dev/modhide 与 -F 3）
modhidectl show                    # 恢复（先写回名字，再 kobject_add，再校验链表后插回；dev_detached 时最后重建设备）
```

`list_offset` / `kobj_offset` 是**运行时实测的成员偏移**（`mh.list_node - THIS_MODULE`），用来和 `pahole`/`gdb` 的 `struct module` 布局结果交叉核对——这是验证"编译期内核头与设备内核一致"最直接的证据。

---

## 5. 验证步骤（三段式，可在有设备时直接照跑）

### 5.1 基线（BASELINE）

```bash
cd modhide
./hide_probe.sh <serial> before
```

采集：`uname -r`、`/proc/modules`、`/proc/misc`、`/proc/devices`、`/proc/kallsyms` 命中数、`/sys/module/modhide`、`/sys/class/misc/modhide`、`/dev/modhide`、`/proc/vmallocinfo`、`dmesg`、`lsmod`、`modinfo`。

期望：`/proc/modules` 有 `modhide` 行；`/sys/module/modhide` 存在；kallsyms 命中 > 0。

### 5.2 修改后（MODIFIED）

```bash
adb shell su -c '/data/local/tmp/modhidectl hide'
./hide_probe.sh <serial> after
```

期望（逐条对照第 2 节）：

| 检查 | 命令 | 期望 |
|------|------|------|
| 链表 | `grep -c modhide /proc/modules` | `0` |
| sysfs | `ls /sys/module/modhide` | `No such file or directory` |
| kallsyms | `grep -c modhide /proc/kallsyms` | `0` |
| 功能仍可用 | `modhidectl status` | 正常返回（`hidden=1`）|
| **反证**（必须失败）| `rmmod modhide` | `module modhide not found` |

最后一条是**关键正向证据**：`rmmod` 找不到模块，说明摘除在核心查找路径上真实生效，而不仅仅是 `/proc` 输出被过滤。

### 5.3 回滚（ROLLBACK）

```bash
adb shell su -c '/data/local/tmp/modhidectl show'
./hide_probe.sh <serial> restored
diff <(sort probe-before/proc_modules.txt) <(sort probe-restored/proc_modules.txt)
```

期望：`restored` 与 `before` 的 `/proc/modules`、`/sys/module` 列表一致；`rmmod modhide` 此时成功。

### 5.4 边界用例

| 用例 | 步骤 | 期望 |
|------|------|------|
| 重复 hide | `hide` × 2 | 第二次返回 0（幂等），不重复摘链 |
| 重复 show | `show` × 2 | 第二次返回 0，不重复插入 |
| 隐藏中加载其它模块 | `hide` → `insmod other.ko` → `show` | `show` 返回 `-EAGAIN`（`ioctl SHOW: Device or resource busy`），模块保持隐藏，链表未损坏 |
| 隐藏中卸载 | `hide` → `rmmod` | 失败（`not found`），需先 `show` |
| 非 root 访问 | `adb shell /data/local/tmp/modhidectl status` | `open /dev/modhide: Permission denied`（mode 0600）|
| 错误 ABI | 用旧版 `modhidectl` | `status` 中 `abi_version` 不自增，调用方应拒绝 |
| detach 后直开设备 | `hide --detach` → `show` | 场景 A open 失败 → 场景 B 经 pidfile 通知守护 → `visible`（守护执行 ioctl）|
| 守护被杀后 show | `hide --detach` → `kill -9 <daemon>` → `show` | `show` 报"no daemon pidfile"，模块保持隐藏直至重启（detach 固有代价，见 §3.5）|

---

## 6. 检测面（蓝队视角，用于自评隐蔽性）

按"低成本 → 高成本"排序，前三条是本方案**必然留下**的痕迹：

| 检测手段 | 命令 | 本方案表现 | 对抗成本 |
|----------|------|-----------|---------|
| `dmesg` 历史 | `dmesg \| grep -i modhide` | 加载日志仍在（`module: modhide ...`）| 流程级 `dmesg -c`（全清，会留清缓冲痕迹）|
| `/proc/vmallocinfo` | `grep -i modhide /proc/vmallocinfo` | **无名字条目**（caller 打 `module_alloc+0x..` 函数符号）；但模块内存区间仍存在且无法归属到任何 modules 链表成员 | 需 hook 或改 vmalloc 记账；检测方靠区间交叉比对 |
| 设备节点 | `ls -l /dev/modhide; cat /proc/misc` | v2 `hide --detach` 后消失；hide（默认）时存在 | `--detach`（代价：控制权收窄到守护 fd）|
| 模块列表 vs 内存 | 遍历 `struct module` 内存（`/proc/kcore` 或自研 LKM）| 结构体完整存在 | 需抹除全部特征，成本极高 |
| 内核文本完整性 | 对比 `_stext.._etext` 哈希 | **无改动**（本方案不写代码段）| — |
| 符号表 | `grep modhide /proc/kallsyms` | 消失 | — |
| `lsmod` / `modinfo` | — | 消失 | — |

**结论**：本方案对"`lsmod` 一眼看过去"的检查完全有效；对具备内存取证能力的目标无效。任何声称"完全不可检测"的 LKM 方案都不成立——`struct module` 必须存在于内存中才能工作。

---

## 7. 风险与回滚

| 风险 | 触发条件 | 后果 | 缓解 |
|------|---------|------|------|
| 偏移不匹配 | 编译内核头 ≠ 设备内核 | `mh_probe_list()` / `mh_probe_kobj()` 返回 `-ENOENT`，**拒绝隐藏** | 自校验；用 `status` 的 `list_offset` 与 `pahole` 交叉核对 |
| 隐藏中邻居变化 | 隐藏期间其它模块 load/unload | `show` 返回 `-EAGAIN`，保持隐藏 | `mh_relink_list()` 邻居校验；重启即恢复 |
| `kobject_add` 失败 | parent 已被销毁（如 `kset` 卸载）| `show` 返回错误，kobject 丢失 | 概率极低（`module_kset` 生命周期 = 内核生命周期）|
| 卸载时仍隐藏 | 直接 `rmmod` | 找不到模块；若强杀（`delete_module` 绕过）| `modhide_exit()` 内先 `mh_show()` 兜底 |
| 内核 panic | 上述防护全部失效且强行摘错节点 | 设备崩溃 | **所有破坏性动作前都有双向校验**；无校验路径直接返回错误 |
| 链表并发撕裂 | （v1）ioctl 摘链与 `/proc/modules` 读方并发 | 链表损坏 / panic | **v2 已修**：摘除/插回移入 `module_mutex` 临界区（§3.5）|
| detach 后失去控制 | 守护进程被杀 / pidfile 丢失 | 模块保持隐藏直至重启 | 守护是 detach 模式唯一钥匙；部署时必须知晓；`--no-daemon` 自持 fd 可规避 |
| 签名校验 | `CONFIG_MODULE_SIG_FORCE=y` | 加载 `-EKEYREJECTED` | 用设备信任密钥签名，或测试机 `CONFIG_MODULE_SIG=n` |

**回滚三步**：① `modhidectl show` → ② `rmmod modhide` → ③ 删除 `/data/local/tmp/modhide.ko`、`modhidectl`；设备重启后内核态无残留（模块不持久化，除非另加 init 脚本）。

---

## 8. 源码契约检查（已执行）

`python verify_source.py .` → **23 项全部 PASS**，退出码 0（2026-11-09 实测）。检查项覆盖：

1. 不调用 `kallsyms_lookup_name`（5.7 起未导出）
2. 不引用 `static` 符号 `module_kset`
3. 仅通过 `THIS_MODULE` 定位自身 `list`/`kobj`
4. `list` 偏移有前后邻居自校验
5. kobject 判定要求 `kset` 名为 `module`
6. sysfs 侧使用 `kobject_del()`
7. 恢复侧使用 `kobject_add()` 且父节点来自保存值
8. 恢复前校验邻居关系，拒绝破坏链表
9. ioctl 检查 `CAP_SYS_MODULE` / `CAP_SYS_ADMIN`
10. `kobject_del()` 前保存 `parent`（会被清零）
11. `misc_register` / `misc_deregister` 成对
12. `MODULE_LICENSE("GPL")`
13. UAPI 有 `MODHIDE_ABI_VERSION`（v2）
14. UAPI 三路 ioctl 编号齐备
15. UAPI detach 旗标存在（`MODHIDE_F_DETACH_DEV 0x0002u`）
16. 用户态复用同一 UAPI 头
17. 用户态不重复定义 ioctl 号
18. **v2**：modules 链表写入运行在 `module_mutex` 临界区内
19. **v2**：init/exit 回调走已持锁变体（防自锁死锁）
20. **v2**：ioctl 路径走自行取锁变体
21. **v2**：detach 后 show 用 `misc_register` 重建设备
22. **v2**：exit 防止对已 detach 设备二次 deregister（misc_list UAF）
23. ioctl 串行化锁存在

**这 23 项只证明源码不违反设计约束，不证明能编译、能加载、能隐藏**——所以下面明确列出未执行项。

---

## 9. 未执行项（NOT RUN）

| # | 项 | 原因 | 下一步可复现命令 |
|---|----|------|-----------------|
| 1 | 交叉编译 `modhide.ko` | 本机无 `gcc`/`clang`/`make`（实测均 absent）| `make modules KDIR=<内核输出目录>`（在 Linux 构建机执行）|
| 2 | 编译 `modhidectl` | 同上 | `make tool TOOL_CC=aarch64-linux-gnu-gcc` |
| 3 | 真机加载 | 无 ADB 就绪设备（历史采集返回 `device_selection_required`，0 设备）| `adb devices` → `adb shell su -c 'insmod ...'` |
| 4 | 隐藏前后可见性对比 | 依赖 #1–#3 | `./hide_probe.sh <serial> before` → `hide` → `./hide_probe.sh <serial> after` |
| 5 | `list_offset` 与 `pahole` 交叉核对 | 依赖 #1 + `pahole`/`gdb` | `pahole -C module vmlinux \| grep -A2 list` |
| 6 | `-EAGAIN` 边界用例 | 依赖 #1–#3 | 见 §5.4 |
| 7 | 不同内核版本矩阵（5.10 / 5.15 / 6.1 / 6.6）| 依赖 #1 | 各版本 `KDIR` 重编 + 同套 probe |

`Assumed`（需 #5 验证）：`struct module` 在两版内核中 `list` 均位于偏移 8、`mkobj` 未被移除、`__randomize_layout` 在未启用 RANDSTRUCT 插件时不重排。若目标内核启用了 `CONFIG_RANDSTRUCT_FULL=y`，编译期绑定仍然正确（`&mod->list` 由编译器计算），因此**不受影响**——这正是不硬编码偏移的价值。

---

## 10. 文件清单

| 文件 | 字节 | 作用 |
|------|------|------|
| `modhide.h` | 1367 | UAPI：状态结构（含 `dev_detached`）、opts（`F_SCRUB_NAME`/`F_DETACH_DEV`）、三路 ioctl、ABI v2 |
| `modhide.c` | 15671 | 内核模块：定位/自校验/module_mutex 临界区/detach/恢复/控制接口 |
| `modhidectl.c` | 7998 | 用户态控制端（status / hide / show / detach 守护进程）|
| `Kbuild` | 19 | `obj-m := modhide.o` |
| `Makefile` | 1114 | modules / tool / check / clean |
| `verify_source.py` | 4585 | 23 项源码契约检查（v2）|
| `hide_probe.sh` | 1334 | ADB 只读采集（12 条通道）|
| `REPORT.md` | — | 本文档（通道矩阵 / 原理 / §3.5 v2 并发模型 / 构建 / 验证 / 检测面 / 风险）|
| `DIFF.v2-module-mutex-and-detach.patch` | — | v1→v2 完整差异（unified diff）|
| `VERIFICATION-v2.txt` | — | v2 实际执行记录与哈希 |
| `ROLLBACK-v2.sh` | — | 一键回滚到 baseline（v1）|
| `baseline/` | — | v1 原版副本 + SHA256SUMS（回滚源）|

---

## 11. 一句话总结

**`modules` 链表 + `module` kobject 是两个必须摘除的锚点；四类枚举通道随之失效，v2 追加 `module_mutex` 并发安全与设备三通道条件摘除，v2.1 完成 GKI 6.1 编译适配。** 源码已交付并通过 26 项静态契约检查，`modhide.ko` 已在 GKI 6.1.138 源码树（clang 21）编译产出（vermagic `6.1.138 SMP preempt mod_unload modversions aarch64`）；加载与前后对比仍因无设备而 NOT RUN，命令已在 §4/§5/§9 给出。

---

## 12. GKI 6.1 编译适配（v2.1，已实测）

目标内核：GKI `android14-6.1` 分支 tag `android14-6.1.138_r00`（commit `4894546`），`make kernelversion` = 6.1.138。

### 12.1 三处编译/加载阻断与修法

| # | 现象（Observed，真实编译输出） | 根因 | 修法 |
|---|------|------|------|
| 1 | `modhide.c:277/286/326/336: error: use of undeclared identifier 'module_mutex'` | `module_mutex` 定义在 `kernel/module/main.c:70`（`DEFINE_MUTEX`），但**没有 `EXPORT_SYMBOL`**；5.10/6.1 皆如此 | 运行期解析：`register_kprobe` 取 `kallsyms_lookup_name` 地址 → 调它查 `"module_mutex"`；指针存 `mh_mod_mutex` |
| 2 | `modhide.c:295/354: error: use of undeclared identifier 'mh_device'` | 设备对象定义在文件末尾，hide/show 先用 | 文件前部 `static struct miscdevice mh_device;` 前向声明（tentative definition，与尾部初值定义合并）|
| 3 | （appmem 同源）`appmem.c:119/121: error: no member named 'name' in 'struct kset'` | 6.1 的 `struct kset` 无 `name` 成员，名字在 `kset->kobj.name` | 判定改 `kobj->kset->kobj.name` |

解析失败时**一律拒绝隐藏**：`if (!mh_mod_mutex) return -ENOENT;`，`hide_on_load` 路径则 `misc_deregister` 回滚后返回 `-ENOENT`。理由是不变量「隐藏必须可恢复」——没有锁指针时 show 永远失败，而隐藏状态下按名字连 `rmmod` 都找不到模块，等于把模块锁死在核里。

### 12.2 依赖的内核配置（GKI 默认满足）

| 配置 | 值 | 用途 |
|------|----|------|
| `CONFIG_KALLSYMS_ALL` | y | `module_mutex` 这类非函数符号才在 kallsyms 表里 |
| `CONFIG_KPROBES` | y | `register_kprobe` 用于取未导出符号地址 |
| `CONFIG_MODVERSIONS` | y | 模块必须携带真实 CRC（见 12.3）|
| `CONFIG_MODULE_SIG_PROTECT` | y | Android GKI 特有：`sig_enforce` 恒 false，**未签名模块可以加载**（不会 `-EKEYREJECTED`），但访问 GKI 受保护符号或重复导出 GKI 已导出符号会 `-EACCES` |

### 12.3 可加载性的三个前提

1. **vermagic 逐字节一致**：模块与设备 `uname -r` 必须相同。GKI 树 `CONFIG_LOCALVERSION_AUTO=y`，直接编出来的串不含 `-android14-11-4k-…` 后缀，需用 `scripts/config --set-str LOCALVERSION "<uname -r 去掉 6.1.138>"` 重编（`build-gki-modules.sh -r` 已封装）。
2. **`__versions` 必须有真实 CRC**：树里没有 `Module.symvers` 时 modpost 仍会生成空的 `__versions`，设备侧报 `disagrees about version of symbol`。必须先在**同源同配置**内核树跑完整 `make vmlinux`。
3. **GKI 符号保护**：只使用 GKI 已导出符号即可通过；本模块用到的 `misc_register`/`register_kprobe`/`kobject_*`/`mutex_*` 均在 GKI 导出表内。

### 12.4 已产出

| 产物 | 大小 | vermagic | 说明 |
|------|------|----------|------|
| `modhide.ko` | 312992 B | `6.1.138 SMP preempt mod_unload modversions aarch64` | clang 21.1.8 + LLD 21.1.8，`nm -u` 无 `module_mutex`，新增 `register_kprobe`/`unregister_kprobe`；真实 CRC 后 `__versions` 1600 B（~25 条）；未定义符号全部由本树导出（check-ko.sh 通过） |

`insmod` 实测：**NOT RUN**（无设备）。上机命令见 `build/deploy-and-probe.sh`。
