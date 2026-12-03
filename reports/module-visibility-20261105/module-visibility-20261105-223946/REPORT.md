# appmem 模块可见性分析

## 结果

- Observed：本次检查对象是 `appmem-module` 源码组件，不是完整 Android 内核源码与构建输出。
- Observed：现有模块按标准机制注册和注销，没有在本次工作中添加模块隐匿实现。
- executed：源码契约检查 9 项通过；采集器单元测试 5 项通过。
- executed：ADB 采集器返回 `device_selection_required`，发现 0 个就绪设备，退出码 2。
- NOT RUN：目标内核编译、MODPOST、模块签名、设备加载、卸载及实际可见性验证。
- 原有模块、内置版本及采集器源码保持不变。这里只新增报告和命令记录。

## 源码证据

路径相对 `D:/xianmu/nh/android-kernel`。

| 位置 | Observed 内容 | 含义 |
|---|---|---|
| `appmem-module/Kconfig:2` | `tristate` | 支持模块配置；实际构建方式须查目标配置 |
| `appmem-module/Kconfig:3` | `depends on MMU && MODULES` | 有明确的配置依赖 |
| `appmem-module/Kbuild:1` | `obj-$(CONFIG_APPMEM_DEBUG) += appmem.o` | 构建对象名称为 appmem |
| `appmem-module/appmem.c:181` | `.owner = THIS_MODULE` | 打开的文件持有模块引用，影响卸载条件 |
| `appmem-module/appmem.c:191-195` | miscdevice，名称 `appmem`，权限 `0600` | 注册设备接口；0600 约束访问，不表示名称不可见 |
| `appmem-module/appmem.c:198-200` | `appmem_init` 调用 `misc_register` | 初始化时注册设备 |
| `appmem-module/appmem.c:203-205` | `appmem_exit` 调用 `misc_deregister` | 退出时注销设备 |
| `appmem-module/appmem.c:208-209` | `module_init` / `module_exit` | 标准模块生命周期 |
| `appmem-module/appmem.c:29,158` | `CAP_SYS_PTRACE` | open 和 ioctl 都检查能力 |
| `appmem-module/appmem.c:70,118` | `mm_access(..., PTRACE_MODE_ATTACH_REALCREDS)` | PID 绑定和每次传输都执行权限判断 |
| `appmem-module/appmem.c:135-136` | `access_remote_vm` | 依赖目标内核导出与兼容性 |
| `appmem/appmem.c:202` | `device_initcall(appmem_init)` | 另有内置组件版本，应与可加载模块区分 |

## 预期可见性：Inferred，尚待设备验证

| 通道 | 预期 | 验证注意事项 |
|---|---|---|
| `/proc/modules` | 常规已加载 appmem 模块可被枚举 | 内置组件通常不列于模块清单；读取失败不是不存在 |
| `/sys/module/appmem` | 常规模块加载时一般存在模块对象 | 受 sysfs 挂载、权限、命名和配置影响 |
| `/sys/class/misc/appmem` | misc_register 成功后通常有 class 对象 | 设备对象与模块对象需分别判断 |
| `/proc/misc` | misc_register 成功后通常列出 appmem | 权限不足或文件不可读须记为未知 |
| `/dev/appmem` | 设备管理机制正常时可形成设备节点 | 节点创建还依赖 Android 设备管理与 SELinux 配置 |

单一清单缺项不足以证明模块隐藏。sysfs 对象可能在内置组件中出现；内置与模块方式均需目标配置证据，不能只按目录是否存在分类。

## 已执行验证

```powershell
python D:/xianmu/nh/android-kernel/module-conversion/verify_source.py D:/xianmu/nh/android-kernel/appmem-module
# exit 0；9 项 PASS。这里只验证源码约定，不证明可编译或可加载。

Set-Location D:/xianmu/nh/android-kernel
python -m unittest -v test_collect_profile
# exit 0；Ran 5 tests；OK。

python collect_profile.py --timeout 5 --out D:/xianmu/nh/android-kernel/output/module-visibility-20261105-223946/device
# exit 2；STATUS: device_selection_required。
```

设备采集错误原文：

```text
Expected exactly one ready device; found 0. Connect/authorize a device or use --serial.
```

原始测试输出与退出码见 `source-validation.txt`、`collector-tests.txt`、`device-collection.txt`。Windows PowerShell 将部分原生命令 stderr 包装为 NativeCommandError；测试真实退出码仍为 0，设备采集退出码为 2。结构化设备证据见 `device/profile.json`。

## 下一步复现命令：NOT RUN

设备连接后，替换 `DEVICE_SERIAL` 为 `adb devices -l` 显示的实际序列号。以下命令只读取信息，不加载或卸载模块。

```powershell
adb -s DEVICE_SERIAL shell uname -r
adb -s DEVICE_SERIAL shell cat /proc/modules
adb -s DEVICE_SERIAL shell cat /proc/misc
adb -s DEVICE_SERIAL shell ls -ld /sys/module/appmem /sys/class/misc/appmem /dev/appmem
```

目标内核版本、真实 `.config`、`Module.symvers`、GKI/KMI 资料、已编译 `.ko` 尚未验证。测试 fixtures 内的合成配置与符号表不作为目标设备证据。

## 文件保全

原有源码 SHA-256 见 `source-hashes.json`；收尾复核见 `source-hash-verification.json`。新增内容仅位于本报告所在目录。

## 工具运行状态

首次直接执行 `adb devices -l` 启动了本机 ADB daemon（5037 端口），随后未返回命令完成回执，工具会话编号为 `46750`。发送 Ctrl+C 后仍没有结束回执，不能宣称该会话已停止。之后通过现有采集器的 5 秒超时路径取得正常的 ADB 枚举返回（退出码 0，0 个就绪设备）。

尝试检查残留进程时，`Get-CimInstance Win32_Process` 返回 `拒绝访问`（`HRESULT 0x80041003`）；等价的 Python 进程检查因本机未安装 psutil 而未执行。没有终止任何未确认归属的进程，没有重启或关闭 ADB daemon。
