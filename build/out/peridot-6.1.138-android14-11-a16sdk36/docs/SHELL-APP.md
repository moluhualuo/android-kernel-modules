# 用 shell 脚本调 mstd 读内存

`mstd` 是一个 misc 字符设备（`/dev/mstd`，主次设备号 10:100）。它的全部能力通过
`ioctl` 暴露，**不是** `read()`/`write()` 接口。所以 shell 这一层能做的事只有一件：
调用一个已经封装好 ioctl 的用户态程序 —— 也就是 `appmemctl`。

```
shell 脚本  →  appmemctl（一次调用 = 一次 fork/exec）
                  ↓  open("/dev/mstd")
                  ↓  ioctl(APPMEM_BIND, {pid})
                  ↓  ioctl(APPMEM_READ/WRITE, {addr, buf, len})   ×N 次
              /dev/mstd  →  内核 mstd.ko  →  access_remote_vm()
```

## 为什么不能纯 shell 干

Android 的 `toybox` 没有 `ioctl` 命令，`mksh` 也没有原生 ioctl 能力。想绕过
`appmemctl` 只有两条路：自己写一个 ioctl 小工具，或者用 `python -c` 的
`fcntl.ioctl`（Android 上一般不装 python）。所以 `appmemctl` 就是唯一的入口。

---

## ★ 第一个坑：Android shell 的算术是 32 位

这一条能把你所有脚本默默毁掉，而且报错看起来像内核问题。

```
$ A=514914045952          # 0x77e344d000，一个普通 mmap 地址
$ echo $((A))
-482029568                # ← 32 位有符号截断
$ echo $((A + 8323072))
-473706496
$ [ 514914045952 -gt 0 ] && echo yes || echo no
no                        # ← test 的比较也是 32 位
```

`printf` / `expr` / `awk` 反而是 64 位的：

| 写法 | 结果 | 可用 |
| --- | --- | --- |
| `$(( 0x77e344d000 ))` | `-482029568` | ✗ 32 位有符号 |
| `[ 514914045952 -gt 0 ]` | false | ✗ 32 位比较 |
| `printf '%d' 0x77e344d000` | `514914045952` | ✓ |
| `printf '%x' 514914045952` | `77e344d000` | ✓ |
| `expr 514914045952 + 8323072` | `514922369024` | ✓（不认 `0x` 前缀） |
| `awk '{printf "%.0f", $1+$2}'` | `514922369024` | ✓（double，53 位精度） |
| `dd ... skip=514914045952 bs=1` | 正确 lseek | ✓（dd 内部 strtoll） |

实测记录：`sh/test-arith.sh`、`sh/test-arith2.sh`、`sh/test-cmp.sh`。

**踩过的坑**：`detect-read.sh` 早期版本用 `$((ADDR + off))` 算地址，6400 次
ioctl 全部报 `read: Bad address`，看起来像模块读不了大地址 —— 实际是地址被
截断成 `0x12766000`（另一个进程的另一块内存）。教训：

> 设备侧脚本里地址算术一律走 `printf` / `expr` / `awk`，
> 绝不出现 `$((addr + off))`，也绝不用 `[ $a -gt $b ]` 比较地址。

---

## 直接调 appmemctl

```
appmemctl [-d DEV] selftest
appmemctl [-d DEV] PID read  ADDRESS LENGTH
appmemctl [-d DEV] PID write ADDRESS HEX
appmemctl [-d DEV] PID dump  ADDRESS LENGTH [-o FILE]
appmemctl [-d DEV] hide [--scrub]
appmemctl [-d DEV] detach
appmemctl [-d DEV] status
```

- `ADDRESS` 可以写 `0x7fc7657000` 或十进制 `548658339840`（内部 `strtoull(..., 0)`）。
  直接把 shell 变量传进去即可 —— 解析发生在 C 里，64 位，不受 shell 算术影响。
- `read` 的 `LENGTH` **1..65536**；`dump` 的 `LENGTH` **1..4294967295**。
- `read` / `dump`（无 `-o`）往 stdout 打**一行小写 hex**，不带前缀不带空格。
- `dump -o FILE` 写二进制。
- `write` 的 `HEX` 是偶数个字符，最长 131072 字符（65536 字节）。
- 每次调用都重新 `bind`，`bind` 内部会重做 `mm_access(PTRACE_MODE_ATTACH_REALCREDS)`
  —— 权限检查是每次操作都做的，不是只在 open 时做一次。

### `dump` 是关键的那一条

`read` 单次只能 65536 字节，想读 512 MiB 就得在 shell 里循环 8192 次，
每次 fork/exec 一个 `appmemctl` —— 实测只有 **4.4 MB/s**，512 MiB 要 116 秒。

`dump` 把切块循环放进 **C 进程内部**：一次 fork/exec，内部调 N 次 ioctl。

```sh
su -c '/data/local/tmp/appmemctl 1234 dump 0x77e344d000 8388608 -o /data/local/tmp/heap.bin'
# → dumped 8388608 bytes  0x77e344d000 .. 0x77e3c4d000 -> /data/local/tmp/heap.bin
```

同时也顺手解决了 32 位算术问题：`address + off` 在 C 里做，永远是 64 位。

最小例子：

```sh
su -c '/data/local/tmp/appmem6*/appmemctl 1234 read 0x7fc7657000 16'
# → 001fae6f000000004020730800000000

su -c '/data/local/tmp/appmem6*/appmemctl 1234 write 0x7fc7657000 deadbeef'
# → wrote 4 bytes
```

## 用 `memtool.sh`

`memtool.sh` 是把这些调用包起来的 shell 前端：

```sh
adb push sh/memtool.sh /data/local/tmp/memtool.sh
adb shell su -c 'chmod 755 /data/local/tmp/memtool.sh'
adb shell su -c 'sh /data/local/tmp/memtool.sh selfcheck'
```

子命令：

| 命令 | 作用 |
| --- | --- |
| `pid <名字>` | 按进程名/命令行找 PID（列全部匹配） |
| `maps <PID> [过滤]` | 列内存段，可 grep 过滤 |
| `seg <PID> <段名子串>` | 打印 `start end len perm path`（十进制） |
| `segx <PID> <段名子串>` | 同上，地址用十六进制 |
| `rd <PID> <ADDR> <LEN>` | 读，stdout 出 hex（任意长度） |
| `rd <PID> <ADDR> <LEN> -o F` | 读，写二进制到 F |
| `wr <PID> <ADDR> <HEX>` | 写 |
| `dump <PID> <段名子串> -o F` | 整段导出 |
| `s <PID> <段名子串> <字符串>` | 段内搜 ASCII，回算虚拟地址 |
| `st` | 模块状态 |
| `selfcheck` | 打印本机 shell 的算术位宽结论 + 模块可用性 |

段名是**子串匹配**（`index()`，不是正则）—— `[vdso]` 不会被当成字符类。

### 典型流程

```sh
MT=/data/local/tmp/memtool.sh

# 0) 先确认本机 shell 的算术行为，和你以为的一致
$MT selfcheck

# 1) 找进程
$MT pid com.miHoYo

# 2) 看它的段分布，找出你想要的那块
$MT maps 8123 anon:dalvik
$MT maps 8123 data/app

# 3) 取段首地址和长度
$MT seg 8123 anon:dalvik-main
# → 33554432 570425344 536870912 rw-p [anon:dalvik-main space]

$MT segx 8123 anon:dalvik-main
# → start=0x2000000 end=0x22000000 len=536870912 perm=rw-p path=[anon:dalvik-main space]

# 4) 整段导出（一次 exec，内部切块）
$MT dump 8123 anon:dalvik-main -o /data/local/tmp/heap.bin

# 5) 段内搜字符串，回算虚拟地址
$MT s 8123 anon:dalvik-main "player_hp"
# →   文件偏移 268435488  =>  虚拟地址 0x21000020

# 6) 定点读 4 字节并人工看
$MT rd 8123 0x21000020 4
# → 64000000

# 7) 写回
$MT wr 8123 0x21000020 0x64000000
```

真机验证输出（`sh/test-memtool-live.sh`，目标 surfaceflinger pid 2103）：

```
--- 1) seg ---
    481880330240 481880334336 4096 r-xp [vdso]
--- 2) segx ---
    start=0x70324e5000 end=0x70324e6000 len=4096 perm=r-xp
    maps 原文: 70324e5000-70324e6000 r-xp 00000000 00:00 0   [vdso]
--- 4) s ---
    文件偏移 490  =>  虚拟地址 0x70324e51ea
--- 5) rd 该地址 8 字节 ---
    6c696e75782d7664        # 字面 "linux-vd"，证明地址回算正确
```

## 性能

内核路径本身很快（64 KiB 块单进程内循环 **8427 MB/s**），慢的从来是进程创建。

| 方式 | 吞吐 | 512 MiB 耗时 |
| --- | --- | --- |
| 单进程内循环 64 KiB（`bench`） | ~8427 MB/s | 63.7 ms |
| `appmemctl read` 循环（每块一次 exec） | **4.4 MB/s** | ~116 s |
| `appmemctl dump`（一次 exec，内部切块） | ~内核路径 | 量级同 `bench` |

所以：**用 `dump`，不要用 shell 循环 `read`**。

如果还要更快（每秒几个 GB 的连续扫描），shell 不是合适的层 —— 用 `appmemscan`
（已编好，静态 aarch64），把 bind + 循环 + 结果处理全放在同一个进程里。

## 硬限制（内核侧，shell 改不了）

1. **单次 ioctl 65536 字节上限**。`APPMEM_MAX_XFER`。`dump` 内部会自动切块，
   但一次 ioctl 本身跨不过这个限制。
2. **`--xp` execute-only 段读不到**。这类段 VMA 没有 `VM_READ`，`mm/gup.c:1100`
   在 `FOLL_FORCE` 未设时直接 `-EFAULT`。`/proc/pid/mem` 能读是因为它恒带
   `FOLL_FORCE`（`fs/proc/base.c:928`）。游戏自己的 `.so` 在 `/data/app` 下是
   `r-xp`，不受影响；受影响的是 `/system/lib64` 的部分系统库。
   实测可查：`sh/scan-xom.sh <PID>`。
3. **没有 VMA 的地址读不到**。`__access_remote_vm` 对无 VMA 地址先试
   `expand_stack()`，失败返回 0 字节 → `Bad address`。典型是 `[stack]` 段上方越界。
4. **VM_IO / VM_PFNMAP / secretmem 读不到**。`gup.c:1069` 和 `:1078` 在
   `FOLL_FORCE` 判断之前就 `-EFAULT`，跟块大小、权限都无关。
5. **跨段大范围读会短读**。`__access_remote_vm` 遇到段间空洞就停。
   `dump` 一个段内是安全的，`dump` 跨两个段会报
   `dump stopped at offset N ...; M of L bytes already written` —— 前面 M 字节有效。

## 权限要求

`appmem_ioctl()` 入口 `if (!capable(CAP_SYS_PTRACE)) return -EPERM;`。
设备上通过 KernelSU 的 `su`（`context=u:r:ksu:s0`）运行即可。

目标进程还要能通过 `am_mm_access(task, PTRACE_MODE_ATTACH_REALCREDS)`：
普通 app 之间在同 uid 下可以，跨 uid 需要 `CAP_SYS_PTRACE`（已满足）。
SELinux 若给目标加了 `neverallow`（如部分系统进程），会在这里失败并返回
`-EACCES` —— 这时 dmesg 里会有 `avc: denied`。

## 自检

| 脚本 | 在哪跑 | 验证什么 |
| --- | --- | --- |
| `sh/test-arith.sh` / `test-arith2.sh` / `test-cmp.sh` | 设备 | 本机 `$(( ))`/`test`/`printf`/`expr`/`awk` 的位宽 |
| `sh/memtool.sh selfcheck` | 设备 | 同上 + 模块可用性，一行判定 |
| `sh/test-memtool-live.sh` | 设备 | `seg`/`segx`/`rd -o`/`s` 端到端，含地址回算逐字节自证 |
| `sh/detect-read.sh` | 设备 | 读取动作对目标的可见性（min_flt/RSS/TracerPid/state） |
| `sh/detect-surface.sh` | 设备 | 模块自身 12 项可检测点 |
| `bash build/tools/setup/selftest-memtool.sh` | WSL | shell 层逻辑（分块、hex→bin、非对齐、边界），用假 `appmemctl` |

⚠ `selftest-memtool.sh` 在 WSL 的 64 位 bash 里跑，**测不出 32 位算术问题** ——
它曾经全绿而设备上全错。位宽必须在设备上测（`test-arith*.sh`）。

---

## 真机验收记录（2026-11-13，peridot / 6.1.138-android14-11）

设备 `e6f3db70`，`su` 走 KernelSU（`context=u:r:ksu:s0`），mstd 已在隐藏态
（`/proc/modules` 0 条、`name_scrubbed=1`）。

`sh/test-memtool-live.sh`：

```
--- 1) seg ---
    481880330240 481880334336 4096 r-xp [vdso]
--- 2) segx ---
    start=0x70324e5000 end=0x70324e6000 len=4096 perm=r-xp path=[vdso]
    maps 原文: 70324e5000-70324e6000 r-xp 00000000 00:00 0   [vdso]
--- 3) vdso dump 与 /proc/pid/mem 的 sha256 ---
    memtool: 2856d7ed84d6c26c5a436ba3f1e7842a6b800f91b129c97d7c6c057a79bc38d4
    /proc  : 2856d7ed84d6c26c5a436ba3f1e7842a6b800f91b129c97d7c6c057a79bc38d4   一致
--- 4) s '[vdso]' linux ---
    文件偏移 490  =>  虚拟地址 0x70324e51ea
--- 5) rd 0x70324e51ea 8 ---
    6c696e75782d7664        # "linux-vd"
```

`sh/detect-read.sh`（目标 = `probe_target hot`，8 MB mlock 后只 `pause()`）：

| 指标 | mstd 读 240 MB | /proc/pid/mem 读 240 MB |
| --- | --- | --- |
| 目标 min_flt | Δ0 | Δ0 |
| 目标 maj_flt | Δ0 | Δ0 |
| 目标 VmRSS | Δ0 kB | Δ0 kB |
| 目标 VmHWM | Δ0 kB | Δ0 kB |
| TracerPid | 0 → 0 | 0 → 0 |
| state | S → S | S → S |
| 全局 pgfault | Δ9778 | Δ21776 |
| ioctl/dd 失败 | 0 / 30 | 0 / 30 |

⇒ 两条路径对目标的可见影响**完全一致且全为零**，只有全局 pgfault 计数不同
（无法归因到具体进程）。

`sh/acceptance-appmem.sh` → **11/11 ALL GREEN**，吞吐
`4749.63 MB/s` / `4139.82 MB/s`（64 KiB × 2000 / 8192）。
`sh/acceptance-modhide.sh` → **23/23 ALL GREEN**，`WARNING|Call trace` 计数 0。

### 本轮修掉的两个脚本坑

1. **`set -- $var` 会 glob 展开**。段名 `[vdso]` 是一个合法的 glob pattern，
   `set -- 481880330240 481880334336 4096 r-xp [vdso]` 会把 `[vdso]` 展开成当前
   目录下某个单字符文件名（实测变成了 `d`），于是 `segx` 打出 `path=d`。
   修法：拆成 `seg_nums`（只取前 4 个无空格字段）与 `seg_path`（单独取 path）。
2. **dd 的 `bs` 与 `iflag=skip_bytes,count_bytes` 不能混用**。原来写
   `dd bs=$VLEN skip=$VS_D count=1 iflag=skip_bytes,count_bytes`，读出来是 0 字节，
   sha256 自然对不上，看起来像模块读错。改成 `dd bs=1 skip=$VS_D count=$VLEN`
   后两条路径 sha256 逐字节相同（4096 字节这种量级，`bs=1` 的慢可以接受）。

