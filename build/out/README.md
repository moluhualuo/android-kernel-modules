# 交付目录

按「内核版本 + KMI + Android 版本」分平台存放。

```
out/
├── peridot-6.1.138-android14-11-a16sdk36/          ← 本机设备（当前唯一平台）
│   ├── module/      内核模块（文件名带版本后缀）
│   ├── bin/         设备端可执行文件
│   ├── sh/          设备侧 / 主机侧脚本
│   ├── host/
│   ├── patches/     源码补丁
│   ├── docs/
│   ├── MANIFEST.md  产物真值表（vermagic / this_module / CRC）
│   └── SHA256SUMS
└── archives/
    ├── obsolete-univ/      __versions 为空的旧方案（不可用，vermagic 整串比较会拒）
    ├── fallback-nokprobe/  抹掉 kprobe 符号名的应急版
    └── refs/               参考用第三方 .ko（冻结 oracle）
```

新增平台时按同样命名约定建 `out/<device>-<kver>-<kmi>-a<android>sdk<sdk>/`。

命名示例：`mstd-6.1.138-android14-11-a16sdk36.ko`
