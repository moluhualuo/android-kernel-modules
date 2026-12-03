# android-kernel

Android GKI 6.1 外部模块（`mstd` 跨进程读写内存 / `modhide` 模块自隐藏）的源码、构建产物与实机验证脚本。
目标设备：**peridot / Redmi Turbo 3 (24069RA21C)**，内核 `6.1.138-android14-11-g0c3d559bcd85-ab14529422`，Android 16 (SDK 36)。

## 目录结构

```
android-kernel/
├── src/                          源码（不改这里的东西就不会动产物）
│   ├── mstd/                     当前 mstd 模块（Kbuild + appmem.c/h + appmemctl.c + appmemscan.c）
│   │                            baseline/  改造前的原始版本，用于 diff 与回滚
│   ├── mstd-legacy/              mstd 早期原型（ADDITIONS.patch / ROLLBACK.sh 四件套）
│   ├── modhide/                  modhide 模块 + modhidectl
│   │                            baseline/  同上
│   └── module-conversion/        早期模块格式转换试验（fixtures / runs / VERIFICATION.*）
│
├── build/
│   ├── out/                      交付视图，按「设备-内核版本-KMI-Android」分平台
│   │   ├── peridot-6.1.138-android14-11-a16sdk36/
│   │   │   ├── module/           4 个 .ko（文件名带完整版本后缀）
│   │   │   ├── bin/              7 个 aarch64 静态可执行文件
│   │   │   ├── sh/               39 个设备侧脚本
│   │   │   ├── host/             9 个主机侧脚本（编译 / 推送 / CRC 对齐）
│   │   │   ├── patches/          2 个源码补丁
│   │   │   ├── docs/             设计文档 + 设备 .config
│   │   │   ├── MANIFEST.md       产物真值表（vermagic / this_module / __versions / sha256）
│   │   │   └── SHA256SUMS
│   │   └── archives/
│   │       ├── obsolete-univ/    __versions 为空的旧方案（本平台不可用，留档）
│   │       ├── fallback-nokprobe/ 抹掉 kprobe 符号名的应急版
│   │       └── refs/             第三方参考 .ko（CRC oracle 冻结样本）
│   ├── tools/                    分析 / 校验工具（Python + C 源码）
│   │   ├── gen-manifest.py       从 out/<plat> 重建 MANIFEST.md + SHA256SUMS
│   │   ├── verify-out.py         交付自检：哈希 / this_module / vermagic / 架构 / sh -n
│   │   ├── check-versions.py     解析各 .ko 的 __versions 条目与 CRC
│   │   └── scratch/              一次性探针脚本（历史留档，不可直接重跑）
│   ├── artifacts/                逆向取证的二进制与数据
│   │   ├── boot_kernel.bin       从 boot.img 解出的 raw arm64 Image（35 MB）
│   │   ├── ramdisk.bin           init_boot 的 LZ4 ramdisk
│   │   ├── init_boot/            解包后的 cpio 内容（kernelsu.ko / build.prop …）
│   │   └── truthcheck/           已知真值比对数据（truth.bin / from_mstd.bin）
│   ├── logs/                     构建期证据（CRC 报告、kmod 分析、配置键）
│   ├── research/                 OEM 内核源码调研缓存 + 目标清单
│   ├── vmods/                    315 个设备 vendor 模块（CRC oracle，勿删）
│   ├── refgki/                   GKI 参考模块
│   └── vendor-mods.tar           vmods/ 的打包存档（78 MB）
│
├── reports/
│   ├── VERIFICATION-root.txt     早期根级验收记录
│   └── module-visibility-20261105/  模块可见性试验的采集数据与报告
│
└── system-prompt.md              会话提示词备份（与代码无关）
```

## 快速开始

```bash
# 1) 推送到设备（模块 + CLI；加 --all 连测量工具一起推）
cd build/out/peridot-6.1.138-android14-11-a16sdk36
ADB=/mnt/e/platform-tools/adb.exe ./sh/install-6.1.138-android14-11-a16sdk36.sh

# 2) 设备侧建短名链接并核对 vermagic
adb push sh/install-device-6.1.138-android14-11-a16sdk36.sh /data/local/tmp/
adb shell su -c 'sh /data/local/tmp/install-device-6.1.138-android14-11-a16sdk36.sh'

# 3) 用
adb shell su -c '/data/local/tmp/appmem6*/appmemctl status'
adb shell su -c '/data/local/tmp/appmem6*/appmemctl 1234 read 0x7000000000 64'
```

内核只读模块内 `.modinfo` 的 `name` 字段，**不看 `.ko` 文件名**——所以版本化改名不影响
`insmod` / `rmmod`；短名符号链接只是给仍按 `mstd.ko` / `appmemctl` 硬编码的旧脚本用。

## 交付自检

```bash
python3 build/tools/verify-out.py
# 期望：===== 结果：72 通过 / 0 警告 / 0 失败 =====
```

检查六项：SHA256SUMS 逐条复现、`this_module == 1088`、vermagic 逐字节等于设备
`uname -r` + 特性位、模块内 `name` 与文件名前缀一致、用户态产物均为 ELF64 aarch64、
所有 `.sh` 通过 `sh -n` / `bash -n`。

## 两个必须记住的约束

1. **`CONFIG_DEBUG_INFO_BTF_MODULES=y`** —— 编译树 `.config` 缺这一项时
   `struct module` 少 `btf_data_size` / `btf_data` 16 字节，`sizeof` 变 1024 而设备 ABI
   是 1088。1024 的模块装得进内核（`kernel/module/main.c` 没有大小检查），但访问
   `exit` / `refcnt` 等尾部字段会踩错内存。
2. **改过 `.config` 必须全量重编** —— kbuild 不会因 `.config` 变化自动重编 `.o`，
   陈旧 `.o` 与新 `.mod.o` 混链会得到「1088 的段 + 1024 的代码」。

编译命令（缺 `LLVM=1` 会走 gcc 并在 `-fsanitize=kcfi` 上报错）：

```bash
make -C /root/kbuild/gki-6.1.138 ARCH=arm64 LLVM=1 M=<src dir> modules -j8
```
