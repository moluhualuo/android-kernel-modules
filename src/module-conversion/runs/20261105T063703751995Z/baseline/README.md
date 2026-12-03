# Android application memory debug driver

本工程包含内建驱动 `appmem.c`、共享 ioctl ABI `appmem.h`、命令行客户端
`appmemctl.c`，以及跨进程“读取→修改→回读→恢复→目标进程确认”的 selftest。
它不是无需适配即可加载的 GKI 模块，也不包含刷机脚本。

## 接口与实现

```
client → /dev/appmem → APPMEM_BIND(PID) → referenced struct pid
       → APPMEM_READ/WRITE(VA, buffer, length)
       → mm_access(PTRACE_MODE_ATTACH_REALCREDS)
       → access_remote_vm(mm, VA, ..., write ? FOLL_WRITE : 0)
```

- BIND 使用调用方 PID namespace；绑定 PID 对象，防止旧 PID 退出后命中新进程。
- 每次 ioctl 检查 `CAP_SYS_PTRACE`；每次访问检查 ptrace/LSM；设备 mode 为 0600。
- 使用目标进程虚拟地址；不能直接 `memcpy((void *)address, ...)`。
- 正常可写 VMA 才能写入，不使用 `FOLL_FORCE`，不修改只读代码页。
- 单次上限 64 KiB；结构体尺寸 24 字节，ARM32/ARM64 ioctl 编码相同。
- `transferred` 输入必须为 0；正数短传输由客户端报告失败。写失败可能已有部分副作用。
- 读写不是事务或原子快照；应用须暂停相关更新/提供同步，否则值可能被并发覆盖。
- PID 绑定不固定 mm：同一进程 exec 后，下一次访问重新检查新的 mm。
- 地址由目标自己的诊断接口、测试变量地址或调试映射确定；ASLR 下不能硬编码。
- ARM64 传入不带 top-byte tag 的规范地址。本工程未实现 MTE/tagged-pointer 语义。

## 内核集成：先在完整源码副本中操作

预期 API 家族为 Linux/Android common 5.10、5.15、6.1；未对目标源码编译验证。
`mm_access` / `access_remote_vm` 是内核内部接口，不属于稳定的跨版本驱动 ABI。

把整个目录复制为内核树 `drivers/misc/appmem/`，在源码副本中增加：

`drivers/misc/Kconfig`：
```kconfig
source "drivers/misc/appmem/Kconfig"
```

`drivers/misc/Makefile`：
```makefile
obj-$(CONFIG_APPMEM_DEBUG) += appmem/
```

配置片段增加 `CONFIG_APPMEM_DEBUG=y`，使用目标原有 Kleaf/Bazel 或 build.sh 流程。
ARM32 客户端还要求目标内核支持相应的兼容用户空间，以及 `CONFIG_COMPAT=y`。
这里故意使用 Kconfig bool：不假定内部函数可供 `.ko` 引用，也不假定 GKI KMI 放行。
若确实需要模块版，先核对目标 `Module.symvers`、KMI 符号列表、vermagic、
MODVERSIONS、模块签名及 Clang/CFI/LTO 配置，再决定能否用现有导出接口实现。

源码侧核对命令（Linux 构建机）：
```sh
grep -n 'mm_access' include/linux/sched/mm.h kernel/fork.c
grep -n 'access_remote_vm' include/linux/mm.h mm/memory.c
grep -E 'CONFIG_(MMU|MODULES|COMPAT|MODVERSIONS|MODULE_SIG|CFI|LTO)' out/.config
grep -wE 'mm_access|access_remote_vm' out/Module.symvers
```

源码路径/输出目录按实际工程调整。未找到源码、未完成构建或没有设备时，不宣称驱动成功。

## 编译客户端

Linux：
```sh
CC="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android24-clang"
"$CC" -std=c11 -O2 -Wall -Wextra -Werror appmemctl.c -o appmemctl-arm64
```

Windows PowerShell：
```powershell
$cc='E:/toolchain/android-sdk/ndk/29.0.14033849/toolchains/llvm/prebuilt/windows-x86_64/bin/aarch64-linux-android24-clang.cmd'
& $cc -std=c11 -O2 -Wall -Wextra -Werror appmemctl.c -o appmemctl-arm64
```

NDK 编译客户端；内核本身使用目标内核指定的 Clang，不用 NDK 代替。

## 真机最小验证

在已部署包含该驱动的开发内核后：
```sh
adb push appmemctl-arm64 /data/local/tmp/appmemctl
adb shell chmod 755 /data/local/tmp/appmemctl
adb shell su -c '/data/local/tmp/appmemctl selftest'
```

selftest fork 的子进程持有测试变量；父进程通过驱动读取、修改并恢复它。
目标子进程通过独立管道报告实际看到的值，避免只验证客户端缓存。
预期常量为 `0x11223344 → 0xaabbccdd → 0x11223344`，但日志中的地址/PID来自运行时。
失败后尽力恢复已经修改的字节。目标退出或权限撤销后恢复也可能失败，日志会明确报告。
`su` 命令格式因实现而异；SELinux 策略须为专用调试域允许设备访问与 ptrace。
root UID 不等于具有所需 capability/SELinux 权限，不要通过全局 permissive 验证。

一般调用（以实际 PID/地址替换变量）：
```sh
appmemctl "$PID" read "$ADDR" 4
appmemctl "$PID" write "$ADDR" ddccbbaa
```

第二条按原始字节写入；小端目标对应整数 `0xaabbccdd`。
写前保存原始字节，写后回读，最后恢复并回读。代码修改/执行权限、I-cache 一致性不在接口中。

## 回滚

- selftest：内置恢复逻辑；测试子进程最后退出，不触及实际应用。
- 驱动部署：恢复预先备份的开发设备启动镜像/快照；本项目未执行刷写。
- 源码集成：恢复源码副本中两处集成文件并移除新增目录。原始内核源码保持不变。
- 本地新增源文件差异由 `ADDITIONS.patch` 记录；详细实际编译结果见 `VERIFICATION.txt`。

## 已知状态

目标内核源码、手机型号及 uname 尚未提供：内核编译/加载/设备 selftest = NOT RUN。
客户端交叉编译与 ELF 检查的实际结果以 `VERIFICATION.txt` 为准。
