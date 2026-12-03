# appmem loadable-module source variant

这是 ../appmem 的模块化源码副本，原目录未修改。当前没有目标内核源码、
构建输出或设备信息；尚未生成或加载 appmem.ko。

## 源码改动

- Kconfig 改为 tristate，支持 CONFIG_APPMEM_DEBUG=m。
- module_init 注册设备，module_exit 调用 misc_deregister。
- 保留 .owner = THIS_MODULE：打开的文件描述符持有模块引用，不要强制卸载。
- ioctl ABI、PID 对象引用、0600、CAP_SYS_PTRACE、ptrace/LSM 检查不改变。
- 这是正常可见的模块，仍注册 /dev/appmem，没有运行时隐匿逻辑。

## 必须先核对目标内核

实现依赖 mm_access 与 access_remote_vm；许多内核没有导出前者。
出现在源码或 kallsyms 中，不等于可以供模块链接。
需要目标完整构建的 Module.symvers，以及适用的 GKI/vendor KMI 白名单。
未导出时本预检查停止，须针对目标设计导出接口或采用内建版本。
不能仅凭这一份源码生成对任意 Android/GKI 内核通用的模块。

还需匹配内核版本、配置、工具链、MODVERSIONS、签名与 CFI/LTO。
预检查只覆盖两个易缺失的接口；MODPOST 和实际加载检查仍不可省略。

## 外部模块构建（Linux 构建机，NOT RUN）

KDIR 必须是与设备匹配、已完成必要构建的内核输出目录，包含 Makefile、
.config、Module.symvers 和生成头文件。modules_prepare 不保证生成符号版本。
使用内核原有工具链，而不是 NDK 的用户空间编译器。

```sh
export KDIR=/absolute/path/to/matching/kernel/out
python3 check_module_env.py --kernel-out "$KDIR"
make KDIR="$KDIR" ARCH=arm64 LLVM=1
# 如果需要核对 KMI 白名单：
make KDIR="$KDIR" ARCH=arm64 LLVM=1 KMI_LIST=/absolute/path/to/abi_symbol_list
```

编译器 bin 目录需在 PATH 中；ARCH、LLVM、其他参数使用目标实际要求。
Makefile 的递归调用传入 CONFIG_APPMEM_DEBUG=m，Kbuild 选择 appmem.o。
Kleaf/Bazel 项目优先使用目标自身的外部模块规则，不假定上述 make 通用。

## 内核树内构建

复制到源码副本 drivers/misc/appmem/；父级 Kconfig 引入本目录 Kconfig，
父级 Makefile 增加 obj-$(CONFIG_APPMEM_DEBUG) += appmem/。
设置 CONFIG_MODULES=y、CONFIG_APPMEM_DEBUG=m，使用目标原有构建流程。
Kbuild 管理本目录对象；不要同时部署原内建版本与此模块版本。

## 加载和卸载（全部 NOT RUN）

仅在构建、签名、匹配检查完成后的开发设备验证：

```sh
modinfo appmem.ko
adb push appmem.ko /data/local/tmp/appmem.ko
adb push ../appmem/appmemctl-arm64 /data/local/tmp/appmemctl
adb shell chmod 755 /data/local/tmp/appmemctl
adb shell su -c 'insmod /data/local/tmp/appmem.ko'
adb shell su -c 'ls -l /dev/appmem; cat /proc/modules'
adb shell su -c '/data/local/tmp/appmemctl selftest'
# 关闭所有客户端文件描述符之后卸载：
adb shell su -c 'rmmod appmem'
adb shell su -c 'test ! -e /dev/appmem'
```

需要专用调试域的 SELinux 与 capability 配置；检查加载失败的内核日志。
selftest 的子进程提供测试变量，验证读取、修改、回读、恢复和子进程实际值。
ARM32 客户端需要目标兼容用户空间及 CONFIG_COMPAT。

## 源码差异与回滚

修改目录：本目录。原始副本、MODULE.patch、MANIFEST.json、VERIFICATION.txt
和 ROLLBACK 脚本位于 ../module-conversion/。
从 android-kernel 根目录执行：

```powershell
python module-conversion/restore.py --target appmem-module
```

或者使用 module-conversion/ROLLBACK.ps1；Linux 可运行 ROLLBACK.sh。
本机执行策略阻止 .ps1 运行，Windows 请优先使用上述 Python 命令，不必修改策略。
回滚仅在文件仍匹配记录的模块化版本时恢复原源码，移除记录的新增文件。
发现后续修改时停止，避免覆盖。它不操作手机、不刷写、不自动卸载模块。
生产配置不启用该调试接口。
