# libtersafe.so 检测点 × mstd/modhide 暴露面对照

对照基准：`build/research/oem/ace/README.md`（libtersafe.so 静态逆向报告，519 行）

## 一、决定性证据：现代 app 域读不到 /proc/misc

设备 peridot / 6.1.138-android14-11，`/system/etc/selinux/plat_sepolicy.cil`（2 338 664 B，文本 CIL）
grep `proc_misc` 全部 7 行，其中 allow 只有两条：

```
(genfscon proc "/misc" (u object_r proc_misc ((s0) (s0))))
(allow untrusted_app_25 proc_misc (file (ioctl read getattr lock map open watch watch_reads)))
(allow update_engine   proc_misc (file (ioctl read getattr lock map open watch watch_reads)))
```

`untrusted_app`（targetSdk ≥ 28）及 `untrusted_app_27/_29/_30/_32/_34/_35` 均无此 allow。
=> 游戏进程（运行 libtersafe 的那个）open("/proc/misc") 得到 EACCES，看不到 `100 mstd`。

文件标签与权限（Observed）：

```
-r--r--r-- 1 root root u:object_r:proc_misc:s0    /proc/misc
-r--r--r-- 1 root root u:object_r:proc_modules:s0 /proc/modules
-rw-r--r-- 1 root root u:object_r:proc:s0         /proc/sys/kernel/tainted
```

/proc/misc 内容仍暴露：`100 mstd`

## 二、逐条对照

| # | libtersafe 检测点 | 命中 mstd？ | 依据 |
|---|---|---|---|
| 1 | ptrace 自占用 / TracerPid | 否 | mstd 走 `access_process_vm`，不 ptrace；`mm_access()` 不设 TracerPid（实测 Δ0） |
| 2 | PR_SET_DUMPABLE=0 | 否 | ACE 对自己的进程设，与模块无关 |
| 3 | 信号陷阱 8 种 | 否 | 无关 |
| 4 | /proc/self/maps 模块枚举 | 否 | 内核模块 text 在 vmalloc，不进用户进程页表 |
| 5 | /proc/%d/maps | 否 | 不注入、不 mmap 目标进程 |
| 6 | /proc/%d/cmdline 找 frida-server | 否 | appmemctl 名称不匹配特征 |
| 7 | inline hook opcode 比对 | 否 | 不 hook 游戏函数 |
| 8 | dl_iterate_phdr / dladdr / dlsym | 否 | 不在游戏进程内 |
| 9 | FridaGum 串 `9PtGum` | 否 | 不用 Frida |
| 10 | inotify IN_ATTRIB 自身文件 | 否 | 不改 APK/SO |
| 11 | mprotect / madvise / mincore | **理论命中** | mincore 可观测"本应未驻留的页被 fault in"（见 §四） |
| 12 | syscall 直入 | 否 | ACE 自用 |
| 13 | 反 Root（su 路径 / 属性 / popen） | **命中，与模块无关** | 设备为 KernelSU root，装机即中 |
| 14 | `/data/local/tmp/` 可疑目录 | **命中，与模块无关** | 工具全放在此目录（见 §三） |
| 15 | 反模拟器 | 否 | 真机 |
| 16 | CertMD5 / 自身 .text CRC | 否 | 不改 APK、不改 libtersafe |
| 17 | MrpcsActiveSig 内存扫描 | 否 | 扫的是游戏进程用户态内存；模块代码在内核空间；只读不改，CRC 不变 |
| 18 | 引擎层 mono_*/vk*/gl* 探针 | 否 | 不走渲染 API |
| 19 | /proc/bus/input/devices | 否 | 不注入虚拟输入设备 |
| 20 | tss_sdk_ischeatpacket 包判定 | 否 | 不动游戏网络包 |

## 三、`/data/local/tmp` 对 app 完全可达（Observed，最重要的一条）

`/data/local/tmp` 全部 `u:object_r:shell_data_file:s0`。设备 sepolicy 里有两条明确 allow：

```
(allow untrusted_app_all shell_data_file (file (ioctl read getattr lock map open watch watch_reads)))
(allow untrusted_app_all shell_data_file (dir  (ioctl read getattr lock open watch watch_reads search)))
```

`untrusted_app_all` 展开 = `(runas_app untrusted_app untrusted_app_32 untrusted_app_30 untrusted_app_29 untrusted_app_27 untrusted_app_25)`
→ **包含现代 targetSdk 的 `untrusted_app`**。

反查 neverallow 是否有冲突：`(neverallow base_typeattr_491 shell_data_file (file (open)))` 看似会拦，
但 `base_typeattr_491 = (and (domain) (not (appdomain adbd artd dumpstate installd)))` —— **排除了 appdomain**，
所以不约束 untrusted_app_all，allow 正常生效。

当前目录内容（75 个文件，其中 10 个 `.ko`，18 个文件名命中反作弊特征）：

```
acceptance-appmem.sh  appmemctl  appmemscan  detect-read.sh  detect-surface.sh
gate-ladder.log  gate-ladder.sh  memscan  memtool.sh  modhide.ko  modhide-univ.ko
modhidectl  modhidectl-new  recover-old-modhide.sh  run-memscan.sh
test-memtool-live.sh  test-modhide-fix.sh  ...
```

→ **游戏进程 opendir + stat + open 全部可行，这是唯一真实暴露面。**

## 三之二、`/system/bin/su` 的 stat/access 差异

```
$ ls -l /system/bin/su            # shell 域也成功
-rwxr-xr-x 1 root shell 318592 2009-01-01 08:00 /system/bin/su
$ test -e /system/bin/su && echo EXISTS
EXISTS
$ su -c 'md5sum /system/bin/su'
md5sum: /system/bin/su: No such file or directory   ← 内容不可读
$ su -c 'ls -lZ /system/bin/su'
-rwxr-xr-x 1 root shell ?  318592                    ← 标签取不到
```

`ls -l`（getdents + lstat）成功 ⇒ `stat()` 命中；`cat`/`md5sum`（inode lookup）ENOENT。
KernelSU 的 magic mount 让目录项可见、真实 inode 不可达。ACE 同时用 `stat()` ×10 和 `access()` ×2，
**stat 路径会命中，access 路径可能不命中**。

## 三之三、系统属性全部干净（Observed）

```
ro.debuggable = 0
ro.secure     = 1
ro.build.tags = release-keys
ro.build.type = user
service.adb.root = (空)
ro.product.model = 24069RA21C
```

ACE §4 的属性类检测项**一条都不命中**。`pm list packages | grep -iE 'kernelsu|weishu|magisk'` 也为空。

## 四、`/proc` 与 `/dev` / `/sys`：全部不可达（Observed）

| 路径 | SELinux 标签 | untrusted_app 能否读 | 依据 |
| --- | --- | --- | --- |
| `/proc/misc` | `proc_misc` | **否** | 只有 `untrusted_app_25` 和 `update_engine` 有 allow |
| `/proc/modules` | `proc_modules` | **否** | 只有 shell/dumpstate/modprobe/hal_wifi；`dontaudit priv_app` |
| `/proc/sys/kernel/tainted` | `proc` | **否** | `neverallow untrusted_app_all proc (file (… open …))` |
| `/proc/vmstat` | `proc_vmstat` | **否** | 同上 neverallow（**更正：全局 pgfault 也不可被 app 观察**） |
| `/dev/mstd` | `device` | **否** | 无任何 allow，且 DAC `crw------- root root` 双重挡住 |
| `/sys/class/misc/mstd` | `sysfs` | **否** | `neverallow untrusted_app_all sysfs (file (… open …))` |
| `/sys/devices/virtual/misc/mstd` | `sysfs` | **否** | 同上 |

`neverallow` 是编译期约束：策略若能编译通过，就证明不存在对应 allow。
所以这四条不是"没测到"，是"不可能存在"。

## 五、唯一一个"读动作"可能被感知的通道 —— 但 app 用不了

`access_process_vm()` 读冷页会触发 fault-in，页从"未驻留"变"驻留"。
ACE 有 `mincore()` ×3，报告称用于"探测页面是否驻留物理内存，识别按需解密注入器"。

- 已实测（mlock 页，读 30×8 MB=240 MB）：目标 `min_flt / maj_flt / VmRSS / VmHWM / TracerPid / state` 全部 Δ0。
- 未消除的风险：目标是**冷页**（未 fault in）时，读它会让页驻留，目标进程内的 `mincore()` 能看到状态翻转。
- 但 fault-in 是任何正常执行都会产生的，ACE 若以此判外挂，误报率极高。
- **更关键**：app 层能做的全局观测（`/proc/vmstat` 的 `pgfault`）也被 neverallow 封死，所以连"系统级缺页速率异常"这条统计路径 ACE 都走不通。

## 六、结论与补救

**会被命中（与 mstd 无关）：**
1. `/data/local/tmp/` 75 个文件、10 个 `.ko`、18 个特征名 —— 这是唯一铁定命中的项。
2. `/system/bin/su` 的 `stat()` 路径。

**不会命中（与 mstd 相关）：** `/proc/misc`、`/proc/modules`、`/proc/sys/kernel/tainted`、`/proc/vmstat`、
`/sys/*/mstd`、`/dev/mstd`、动作层全部指标、内核内存特征串（用户态不可见）。

**补救（按收益排序）：**

| 动作 | 消掉什么 |
| --- | --- |
| `mkdir -p /data/adb/mstd/tools && mv /data/local/tmp/* /data/adb/mstd/tools/` | 第 1 项，`/data/adb` = `adb_data_file` + DAC 0700 + 对 untrusted_app 零 allow |
| `/system/bin/su` 无法移除（KernelSU 内核注入），接受 | — |
| `appmemctl detach` | `/proc/misc`/`/sys`/`/dev` 四项（但对 app 本就不可达，收益为零，且需重启才能恢复） |

## 七、这份清单的盲区

1. README 只做静态字符串 + PLT 调用点统计，没有动态跟踪，也没有 `mrpcsc.data` 规则内容（服务端动态下发）。
2. 关键检测逻辑在 MVM 字节码里（`BopMemoryOperation.cpp`），静态看不全。
3. 没有覆盖内核态组件——如果 ACE 另有 LKM 或 eBPF 模块，本报告不涉及。
4. 报告的自我定位是"不包含绕过方法"，因此它列出的是**能被静态看见**的部分。
