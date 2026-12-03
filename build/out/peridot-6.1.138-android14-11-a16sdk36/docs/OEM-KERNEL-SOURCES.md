# Android GKI 与小米、一加、OPPO、vivo/iQOO 官方内核源码地址

核对日期：2026-11-12。只读取官方网页、README 和版本字段；没有克隆、拉取、同步仓库或下载源码包。

这份目录同时包含 GKI 相关公共内核、厂商平台内核、模块/设备树和早期非 GKI 内核。条目数量不是 GKI 版本数量。

| 来源 | 本次收录 | 官方入口 |
| --- | ---: | --- |
| 小米 / Redmi / POCO | 261 个官方 README 条目 | [MiCode/Xiaomi_Kernel_OpenSource](https://github.com/MiCode/Xiaomi_Kernel_OpenSource) |
| 一加 | 102 个 kernel 相关仓库 | [OnePlusOSS](https://github.com/OnePlusOSS) |
| OPPO | 154 个 kernel 相关仓库 | [oppo-source](https://github.com/oppo-source) |
| vivo / iQOO | 125 个公开手机源码条目 | [vivo Open Source](https://opensource.vivo.com/Project) |

小米表来自官方 README 中的源码链接。一加、OPPO 表来自各自官方 GitHub 组织的 `kernel` 搜索结果；已读取全部 4 / 6 页并核对去重后的数量。未将每个仓库的全部分支展开为机型列表。

## OPPO Find N5 · SM8750

已确认下列三个官方仓库均存在分支 `oppo/sm8750_v_15.0.1_find_n5`。common 分支根目录 Makefile 的版本字段为 **6.6.30**。

| 用途 | 官方仓库及 Find N5 分支 |
| --- | --- |
| common 公共内核 | [android_kernel_common_oppo_sm8750](https://github.com/oppo-source/android_kernel_common_oppo_sm8750/tree/oppo/sm8750_v_15.0.1_find_n5) |
| 高通 / OPPO 平台内核 | [android_kernel_oppo_sm8750](https://github.com/oppo-source/android_kernel_oppo_sm8750/tree/oppo/sm8750_v_15.0.1_find_n5) |
| 厂商模块和设备树 | [android_kernel_modules_and_devicetree_oppo_sm8750](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8750/tree/oppo/sm8750_v_15.0.1_find_n5) |

版本依据：[common/Makefile](https://github.com/oppo-source/android_kernel_common_oppo_sm8750/blob/oppo/sm8750_v_15.0.1_find_n5/Makefile)。分支提交：

- common：[a65074301259](https://github.com/oppo-source/android_kernel_common_oppo_sm8750/commit/a6507430125991d3e843aaa7ca6d72aa4a214ac2)
- 平台内核：[26e21386fe6d](https://github.com/oppo-source/android_kernel_oppo_sm8750/commit/26e21386fe6d85488c0b96462679cbeead5ae4cc)
- 模块和设备树：[d3b8dd200caa](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8750/commit/d3b8dd200caa6d5eb2f325763b11e3bd1d7e8f25)

编译模块时，需匹配目标固件的内核配置、KMI/符号 CRC 和构建产物；同为 6.6 或同一 SoC 不代表模块可直接互换。这里的版本属于列出的源码分支，不代表手机当前固件的运行内核。

## Google 官方 GKI / Android Common Kernel 分支

| Linux 主版本 | 官方 Android 分支 | 本次读取的 Makefile 版本 |
| --- | --- | --- |
| 5.4 | [android12-5.4](https://android.googlesource.com/kernel/common/+/refs/heads/android12-5.4) | 5.4.302 |
| 5.10 | [android12-5.10](https://android.googlesource.com/kernel/common/+/refs/heads/android12-5.10) | 5.10.270 |
| 5.15 | [android13-5.15](https://android.googlesource.com/kernel/common/+/refs/heads/android13-5.15) | 5.15.220 |
| 6.1 | [android14-6.1](https://android.googlesource.com/kernel/common/+/refs/heads/android14-6.1) | 6.1.177 |
| 6.6 | [android15-6.6](https://android.googlesource.com/kernel/common/+/refs/heads/android15-6.6) | 6.6.144 |
| 6.12 | [android16-6.12](https://android.googlesource.com/kernel/common/+/refs/heads/android16-6.12) | 6.12.96 |

这些是持续维护的源码分支，补丁版本会随提交变化。官方项目总入口：[kernel/common](https://android.googlesource.com/kernel/common/)。

## 已核对版本的机型样例

下面只列本次读取 Makefile 并核对版本的分支；完整官方索引在后面的表格中。

| 品牌 / 机型 | 源码分支 | Makefile 版本 |
| --- | --- | --- |
| 小米 12 / 12 Pro | [zeus-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/zeus-s-oss) | 5.10.43 |
| 小米 13 / 13 Pro | [fuxi-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/fuxi-t-oss) | 5.15.41 |
| 小米 14 / 14 Pro | [shennong-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/shennong-u-oss) | 6.1.25 |
| 小米 15 / 15 Pro | [dada-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dada-v-oss) | 6.6.30 |
| 一加 10 Pro | [oneplus/sm8450_v_15.0.0_oneplus_10_pro](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8450/tree/oneplus/sm8450_v_15.0.0_oneplus_10_pro) | 5.10.226 |
| 一加 11 | [oneplus/sm8550_v_15.0.0_oneplus11](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8550/tree/oneplus/sm8550_v_15.0.0_oneplus11) | 5.15.167 |
| 一加 12 | [oneplus/sm8650_v_15.0.0_oneplus12](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8650/tree/oneplus/sm8650_v_15.0.0_oneplus12) | 6.1.118 |
| 一加 13 | [oneplus/sm8750_b_16.0.0_oneplus_13](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8750/tree/oneplus/sm8750_b_16.0.0_oneplus_13) | 6.6.118 |
| OPPO Find X6 Pro | [oppo/sm8550_v_15.0.0_find_x6_pro](https://github.com/oppo-source/android_kernel_common_oppo_sm8550/tree/oppo/sm8550_v_15.0.0_find_x6_pro) | 5.15.149 |
| OPPO Find X7 Ultra | [oppo/sm8650_v_15.0.0_find_x7_ultra](https://github.com/oppo-source/android_kernel_common_oppo_sm8650/tree/oppo/sm8650_v_15.0.0_find_x7_ultra) | 6.1.75 |
| OPPO Find X8 Pro | [oppo/mt6991_v_15.0.0_oppo_find_x8_pro](https://github.com/oppo-source/android_kernel_oppo_mt6991/tree/oppo/mt6991_v_15.0.0_oppo_find_x8_pro) | 6.6.30 |
| OPPO Find N5 / SM8750 | [oppo/sm8750_v_15.0.1_find_n5](https://github.com/oppo-source/android_kernel_common_oppo_sm8750/tree/oppo/sm8750_v_15.0.1_find_n5) | 6.6.30 |

## vivo / iQOO：官方手机源码目录

官方入口：[vivo Open Source / Project](https://opensource.vivo.com/Project)。已核对全部 5 页，共 125 个公开手机源码条目，包含 vivo 和 iQOO。

该站通过源码包提供内核，下载地址由网页动态生成。完整机型与条目列表见 [VIVO-IQOO-KERNEL-SOURCES.md](D:/xianmu/nh/android-kernel/build/VIVO-IQOO-KERNEL-SOURCES.md)。未下载源码包；以下名称中的 16.0 为 Android 版本，Linux 内核版本尚未读取 Makefile 核验。

| 官方源码条目 | 平台 | 官方标注的机型 |
| --- | --- | --- |
| `android_16.0_kernel_SM8750` | SM8750 | iQOO 13,vivo X200 Ultra,iQOO Neo10 Pro+,iQOO Neo11 |
| `android_16.0_kernel_SM8650` | SM8650 | vivo X Fold5,iQOO Neo9S Pro+,iQOO Neo10,vivo X Fold3 Pro,iQOO 12,vivo X100 Ultra,iQOO 12 Pro |
| `android_16.0_kernel_MT6991` | MT6991 | vivo X200 Pro,vivo X200 Pro 卫星通信版,vivo X200,vivo X200 Pro mini,iQOO Neo10 Pro |
| `android_16.0_kernel_MT6989` | MT6989 | vivo X100,vivo X100 Pro,iQOO Neo9 Pro |
| `android_16.0_kernel_SM8550` | SM8550 | iQOO 11,iQOO 11 Pro,iQOO 11S,iQOO Neo9,iQOO Neo9 Pro,vivo X Fold2,vivo X Fold3,vivo X90 Pro+ |
| `android_16.0_kernel_MT6991T` | MT6991T | iQOO Z10 Turbo+,vivo X200T,vivo X200s |
| `android_16.0_kernel_SM8850` | SM8850 | JOVI X300 Ultra,iQOO 15,iQOO 15 Ultra,vivo X300 Ultra,vivo X300 Ultra 卫星通信版 |
| `android_16.0_kernel_MT6993` | MT6993 | vivo X Fold6,iQOO 15T,vivo X300,vivo X300 Pro,vivo X300 Pro 卫星通信版,vivo X300s,vivo X300s AI版 |

## 小米 / Redmi / POCO：官方 README 全部源码条目

保留官方的设备名称、Android 版本标记和链接目标；其中包含早期内核与单独的模块仓库。

| 分支 / 官方源码地址 | 官方标注的机型 | Android 标记 | 类型 |
| --- | --- | --- | --- |
| [agate-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/agate-u-oss) | Xiaomi 11T | Android U | 内核 |
| [air-t-oss](https://github.com/MiCode/MTK_kernel_modules/tree/air-t-oss) | Redmi 13R 5G, Redmi 13C 5G | Android T | 模块 |
| [alioth-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/alioth-r-oss) | Mi 10S, Redmi K40 | Android R | 内核 |
| [andromeda-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/andromeda-p-oss) | Mi MIX 3 5G | Android P | 内核 |
| [annibale-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/annibale-w-oss) | REDMI K90 / POCO F8 Pro | Android W | 内核 |
| [apollo-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/apollo-q-oss) | Redmi K30S Ultra | Android Q | 内核 |
| [arctic-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/arctic-w-oss) | POCO C81 Pro / REDMI A7 Pro / POCO C81 | Android W | 内核 |
| [ares-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ares-r-oss) | Redmi K40 Gaming | Android R | 内核 |
| [armani-jb-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/armani-jb-oss) | Redmi 1S | Android JB | 内核 |
| [armani-kk-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/armani-kk-oss) | Redmi 1S, Redmi Note Single SIM | Android KK | 内核 |
| [aurora-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/aurora-u-oss) | Xiaomi 14 Ultra | Android U | 内核 |
| [begonia-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/begonia-p-oss) | Redmi Note 8 Pro | Android P | 内核 |
| [begonia-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/begonia-q-oss) | Redmi Note 8 Pro | Android Q | 内核 |
| [begonia-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/begonia-r-oss) | Redmi Note 8 Pro | Android R | 内核 |
| [beryl-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/beryl-u-oss) | POCO M7 Pro 5G / Redmi Note 14 5G | Android U | 内核 |
| [biloba-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/biloba-r-oss) | Redmi Note 8 | Android R | 内核 |
| [bixi-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bixi-v-oss) | Xiaomi MIX Flip 2 | Android V | 内核 |
| [blue-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/blue-u-oss) | POCO C61 / Redmi A3 | Android U | 内核 |
| [bomb-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bomb-q-oss) | Redmi 10X, Redmi 10X Pro | Android Q | 内核 |
| [breeze-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/breeze-u-oss) | Redmi Note 13R | Android U | 内核 |
| [bsp-aristotle-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-aristotle-s-oss) | Xiaomi 13T | Android T | 内核 |
| [bsp-chagall-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-chagall-w-oss ) | Xiaomi 17T | Android W | 内核 |
| [bsp-degas-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-degas-u-oss) | Xiaomi 14T | Android U | 内核 |
| [bsp-duchamp-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-duchamp-u-oss) | Redmi K70E | Android U | 内核 |
| [bsp-klee-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-klee-w-oss) | REDMI Trubo 5 | Android W | 内核 |
| [bsp-klimt-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-klimt-v-oss) | Xiaomi 15T Pro | Android V | 内核 |
| [bsp-manet-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-manet-u-oss) | Redmi K70Pro | Android U | 内核 |
| [bsp-miro-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-miro-v-oss) | REDMI K80 PRO | Android V | 内核 |
| [bsp-plato-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-plato-s-oss) | Xiaomi 12T | Android S | 内核 |
| [bsp-rothko-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-rothko-u-oss ) | Redmi K70 Ultra | Android U | 内核 |
| [bsp-vermeer-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-vermeer-t-oss) | Redmi K70 | Android U | 内核 |
| [bsp-zorn-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-zorn-v-oss) | REDMI K80 | Android V | 内核 |
| [cactus-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cactus-o-oss) | Redmi 6A, Redmi 6 | Android O | 内核 |
| [cactus-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cactus-p-oss) | Redmi 6A, Redmi 6 | Android P | 内核 |
| [camellia-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/camellia-r-oss) | Redmi Note 10 | Android R | 内核 |
| [camellian-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/camellian-t-oss) | POCO M3 Pro 5G / Redmi Note 10 5G / Redmi Note 10T | Android T | 内核 |
| [cancro-kk-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cancro-kk-oss) | Mi 3, Mi 4, Mi Note | Android KK | 内核 |
| [cancro-m-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cancro-m-oss) | Mi 3, Mi 4, Mi Note | Android M | 内核 |
| [cannon-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cannon-q-oss) | Redmi Note 9 | Android Q | 内核 |
| [cannon-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cannon-r-oss) | Redmi Note 9 | Android R | 内核 |
| [cappu-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cappu-n-oss) | Mi Pad 3 | Android N | 内核 |
| [cas-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cas-q-oss) | Mi 10 Ultra, Mi 10 Pro, Mi 10, Redmi K30 Pro | Android Q | 内核 |
| [cepheus-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cepheus-p-oss) | Mi 9 | Android P | 内核 |
| [cepheus-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cepheus-q-oss) | Mi 9, Redmi K20 Pro | Android Q | 内核 |
| [cezanne-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cezanne-q-oss) | Redmi K30 Ultra | Android Q | 内核 |
| [cezanne-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cezanne-r-oss) | Redmi 10X, Redmi 10X Pro, Redmi K30 Ultra | Android R | 内核 |
| [charoite-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/charoite-v-oss) | REDMI Note 15 Pro | Android V | 内核 |
| [chenfeng-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/chenfeng-u-oss) | Civi 4 pro | Android U | 内核 |
| [chopin-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/chopin-r-oss) | Redmi Note 10 Pro | Android R | 内核 |
| [clover-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/clover-o-oss) | Mi Pad 4 | Android O | 内核 |
| [cmi-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/cmi-r-oss) | Redmi K30S Ultra, Mi 10 Ultra, Mi 10 Pro, Redmi K30 Pro, Mi 10 | Android R | 内核 |
| [corot-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/corot-t-oss) | Redmi K60 Ultra | Android T | 内核 |
| [courbet-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/courbet-r-oss) | Mi 11 Lite | Android R | 内核 |
| [creek-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/creek-v-oss) | POCO M7 / Redmi 15 | Android V | 内核 |
| [crux-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/crux-p-oss) | Mi9 Pro 5G | Android P | 内核 |
| [curtana-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/curtana-q-oss) | Redmi Note 9 Pro,Redmi Note 9 Pro Max | Android Q | 内核 |
| [dada-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dada-v-oss) | Xiaomi 15 / Xiaomi 15 Pro | Android V | 内核 |
| [dagu-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dagu-s-oss) | Xiaomi Pad 5 pro 12.4 | Android S | 内核 |
| [daisy-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/daisy-o-oss) | Mi A2 lite, Redmi 6pro | Android O | 内核 |
| [daisy-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/daisy-p-oss) | Mi A2 lite | Android P | 内核 |
| [daisy-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/daisy-q-oss) | Mi A2 Lite | Android Q | 内核 |
| [dandelion-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dandelion-q-oss) | Redmi 9C, Redmi POCO C3, Redmi 9A | Android Q | 内核 |
| [darwin-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/darwin-w-oss) | POCO X8s | Android W | 内核 |
| [dash-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dash-w-oss) | REDMI Turbo 5 Max | Android W | 内核 |
| [daumier-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/daumier-s-oss) | Xiaomi 12 Pro | Android S | 内核 |
| [davinci-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/davinci-p-oss) | Redmi K20 | Android P | 内核 |
| [dew-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dew-v-oss) | REDMI 15C / POCO C85 | Android V | 内核 |
| [dijun-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dijun-v-oss) | Xiaomi 15 SPro / Xiaomi Pad 7 Ultra | Android V | 内核 |
| [dior-kk-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dior-kk-oss) | Redmi Note Single SIM | Android KK | 内核 |
| [dipper-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dipper-o-oss) | Mi 8/MI 8 Explorer Edition/POCOPHONE F1 | Android 8.1 | 内核 |
| [dipper-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dipper-p-oss) | MIX2S, MIX3, MI 8, POCOPHONE F1, MI 8UD, MI 8 Explorer Edition | Android P | 内核 |
| [dipper-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/dipper-q-oss) | MI 8, MIX2S, POCOPHONE F1, MI 8UD, MIX 3, MI 8 Explorer Edition | Android Q | 内核 |
| [diting-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/bsp-diting-s-oss) | Redmi K50 Ultra | Android S | 内核 |
| [earth-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/earth-s-oss) | Redmi 12C, POCO C55 | Android S | 内核 |
| [elish-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/elish-r-oss) | Xiaomi Pad 5 Pro, Xiaomi Pad 5 Pro 5G | Android R | 内核 |
| [emerald_r-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/emerald_r-u-oss) | Redmi Note 14S | Android U | 内核 |
| [erhu-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/erhu-w-oss) | REDMI Pad 2 SE 4G | Android W | 内核 |
| [ferrari-l-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ferrari-l-oss) | Mi 4i | Android L | 内核 |
| [fire-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/fire-t-oss) | Redmi 12 | Android T | 内核 |
| [flame-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/flame-u-oss) | Redmi 14R 5G, POCO M7 5G, Redmi 14C 5G | Android U | 内核 |
| [flare-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/flare-w-oss) | Redmi Pad SE 8.7 | Android W | 内核 |
| [fleur-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/fleur-s-oss) | Redmi Note 11S, POCO M4 Pro | Android S | 内核 |
| [flourite-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/flourite-v-oss) | POCO M8 Pro 5G / REDMI Note 15 Pro+ / REDMI Note 15 Pro+ 5G Pro | Android V | 内核 |
| [frost-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/frost-r-oss) | POCO C40 | Android R | 内核 |
| [fuxi-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/fuxi-t-oss) | Xiaomi 13, Xiaomi 13 Pro | Android T | 内核 |
| [gale-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/gale-s-oss) | Redmi 13C，POCO C65 | Android T | 内核 |
| [garnet-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/garnet-t-oss) | Redmi Note 13 Pro | Android T | 内核 |
| [gauguin-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/gauguin-q-oss) | Redmi Note 9 Pro | Android Q | 内核 |
| [gauguin-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/gauguin-r-oss) | Redmi Note 9 Pro | Android R | 内核 |
| [gemini-m-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/gemini-m-oss) | Mi 5 | Android M | 内核 |
| [ginkgo-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ginkgo-p-oss) | Redmi Note 8 | Android P | 内核 |
| [ginkgo-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ginkgo-q-oss) | Redmi Note 8, Redmi Note 8T | Android Q | 内核 |
| [goku-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/goku-u-oss-test ) | Xiaomi MIX Fold 4 | Android U | 内核 |
| [gold-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/gold-s-oss) | Redmi Note 13 5G | Android T | 内核 |
| [gram-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/gram-q-oss) | MI POCO M2 Pro,Redmi Note 9 Pro,Redmi Note 9 Pro Max | Android Q | 内核 |
| [grus-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/grus-p-oss) | Mi 8SE, Mi 9SE | Android P | 内核 |
| [gucci-kk-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/gucci-kk-oss) | Redmi Note Dual SIM | Android KK | 内核 |
| [guitar-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/guitar-w-oss) | REDMI Pad 2 SE | Android W | 内核 |
| [haydn-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/haydn-r-oss) | Redmi K40 Pro | Android R | 内核 |
| [hennessy-l-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/hennessy-l-oss) | Redmi Note3,Redmi Note2,Redmi Note2 Pro | Android L | 内核 |
| [hydrogen-m-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/hydrogen-m-oss) | Mi Max, Mi Max Pro | Android M | 内核 |
| [ice-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ice-s-oss) | Redmi POCO C50 | Android S | 内核 |
| [ido-l-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ido-l-oss) | Redmi 2, Redmi 3 | Android L | 内核 |
| [ishtar-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ishtar-t-oss) | Xiaomi 13 Ultra | Android T | 内核 |
| [jasmine-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/jasmine-o-oss) | Mi A2 | Android O | 内核 |
| [jasmine-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/jasmine-p-oss) | Mi A2 | Android P | 内核 |
| [jasmine-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/jasmine-q-oss) | Mi A2 | Android Q | 内核 |
| [jason-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/jason-n-oss) | Mi Note 3 | Android N | 内核 |
| [jason-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/jason-p-oss) | Mi Note 3 | Android P | 内核 |
| [kenzo-l-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/kenzo-l-oss) | Redmi Note 3 Full Netcom | Android L | 内核 |
| [kunzite-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/kunzite-v-oss) | REDMI Note 15 SE 5G / REDMI Note 15 | Android V | 内核 |
| [lancelot-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lancelot-q-oss) | Redmi 10X 4G,Redmi 9,Redmi POCO M2 | Android Q | 内核 |
| [land-m-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/land-m-oss) | Redmi 3S, Redmi 3X | Android M | 内核 |
| [lapis-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lapis-v-oss) | REDMI Note 15 Pro 5G | Android V | 内核 |
| [latte-l-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/latte-l-oss) | Mi Pad 2 | Android L | 内核 |
| [laurel-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/laurel-q-oss) | Mi A3 | Android Q | 内核 |
| [laurel-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/laurel-r-oss) | Mi A3 | Android R | 内核 |
| [laurus-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/laurus-p-oss) | MI CC 9e, Mi A3 | Android P | 内核 |
| [laurus-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/laurus-q-oss) | MI CC 9e | Android Q | 内核 |
| [lavender-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lavender-p-oss) | Redmi Note 7 | Android P | 内核 |
| [lavender-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lavender-q-oss) | Redmi Note 7 | Android Q | 内核 |
| [libra-l-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/libra-l-oss) | Mi 4S, Mi 4C, Mi Note Pro | Android L | 内核 |
| [libra-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/libra-n-oss) | Mi 4S, Mi 4C, Mi Note Pro | Android N | 内核 |
| [light-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/light-u-oss) | POCO M4 5G/Redmi 10 5G/Redmi 11 Prime 5G/Redmi Note 11E | Android U | 内核 |
| [lime-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lime-q-oss) | Redmi Note 9 4G,Redmi POCO M3 | Android Q | 内核 |
| [lisa-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lisa-r-oss) | Mi 11 LE | Android R | 内核 |
| [liuqin-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/liuqin-t-oss) | Xiaomi Pad 6 Pro | Android T | 内核 |
| [lmi-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lmi-q-oss) | Redmi K30 Pro | Android Q | 内核 |
| [lotus-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lotus-o-oss) | Mi Play | Android O | 内核 |
| [malachite-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/malachite-u-oss) | Redmi Note 14 Pro | Android U | 内核 |
| [marble-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/marble-s-oss) | Redmi Note 12 Turbo | Android S | 内核 |
| [markw-m-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/markw-m-oss) | Redmi 4 Premium | Android M | 内核 |
| [mayfly-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mayfly-s-oss) | Xiaomi 12S | Android S | 内核 |
| [merlin-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/merlin-r-oss) | Redmi 10X 4G, Redmi 9 and POCO M2 | Android R | 内核 |
| [mi1_kernel](https://github.com/MiCode/mi1_kernel) | Mi 1 | Android ICS | 内核 |
| [mi2_kernel](https://github.com/MiCode/mi2_kernel) | Mi 2, Mi 2A, Mi 2S | Android KK | 内核 |
| [mido-m-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mido-m-oss) | Redmi Note 4X Standard | Android M | 内核 |
| [mido-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mido-n-oss) | Redmi Note 4X Standard | Android N | 内核 |
| [mist-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mist-w-oss) | REDMI Note 17 5G/REDMI Note 17/POCO M8 Power 5G | Android W | 内核 |
| [mocha-kk-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mocha-kk-oss) | Mi Pad | Android KK | 内核 |
| [mojito-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mojito-r-oss) | Redmi Note 10 | Android R | 内核 |
| [mona-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mona-r-oss) | Xiaomi Civi | Android R | 内核 |
| [mondrian-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/mondrian-s-oss) | Redmi K60 | Android S | 内核 |
| [moon-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/moon-u-oss) | POCO M6/Redmi 13 | Android U | 内核 |
| [moonstone-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/moonstone-s-oss) | Redmi POCO X5 5G | Android S | 内核 |
| [munch-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/munch-s-oss) | Redmi K40S | Android S | 内核 |
| [muyu-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/muyu-v-oss) | Xiaomi Pad 7 Pro | Android U | 内核 |
| [nabu-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/nabu-r-oss) | Xiaomi Pad 5 | Android R | 内核 |
| [nitrogen-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/nitrogen-o-oss) | MI MAX3,Mi Note 3 | Android O | 内核 |
| [nitrogen-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/nitrogen-p-oss) | MI MAX3,MI 8Lite | Android P | 内核 |
| [nitrogen-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/nitrogen-q-oss) | MI MAX3,MI 8Lite | Android Q | 内核 |
| [odin-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/odin-r-oss) | MIX 4 | Android R | 内核 |
| [olive-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/olive-p-oss) | Redmi 8, Redmi 8A | Android P | 内核 |
| [olive-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/olive-q-oss) | Redmi 7A, Redmi 8, Redmi 8A, Redmi 8A | Android Q | 内核 |
| [olivewood-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/olivewood-p-oss) | Redmi 8A Dual | Android P | 内核 |
| [onc-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/onc-p-oss) | Redmi 7, Redmi Y3 | Android P | 内核 |
| [onc-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/onc-q-oss) | Redmi 7, Redmi Y3 | Android Q | 内核 |
| [onyx-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/onyx-v-oss) | REDMI Turbo 4 Pro | Android V | 内核 |
| [oxygen-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/oxygen-n-oss) | Mi Max 2 | Android N | 内核 |
| [pearl-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/pearl-s-oss) | Redmi Note 12T Pro | Android S | 内核 |
| [peridot-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/peridot-u-oss) | Redmi Turbo 3 | Android U | 内核 |
| [perseus-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/perseus-p-oss) | MIX 3 | Android P | 内核 |
| [phoenix-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/phoenix-q-oss) | Redmi K30, Redmi K20 | Android Q | 内核 |
| [phoenix-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/phoenix-r-oss) | Redmi K20, Redmi K30, MI Note 10 Lite, MI CC9 Pro | Android R | 内核 |
| [piano-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/piano-w-oss) | Xiaomi Pad 8 Pro | Android W | 内核 |
| [picasso-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/picasso-q-oss) | Redmi K30 5G | Android Q | 内核 |
| [picasso-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/picasso-r-oss) | Mi 10 Lite 5G, Redmi K30 5G, Mi 10 Lite Zoom | Android R | 内核 |
| [pine-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/pine-p-oss) | Redmi 7A | Android P | 内核 |
| [pipa-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/pipa-t-oss) | Xiaomi Pad 6 | Android T | 内核 |
| [pisces-kk-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/pisces-kk-oss) | Mi 3 China Mobile | Android KK | 内核 |
| [pissarro-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/pissarro-r-oss) | Redmi Note 11 Pro, Redmi Note 11 Pro+ | Android R | 内核 |
| [pissarro-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/pissarro-s-oss) | Redmi Note 11 Pro | Android S | 内核 |
| [platina-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/platina-o-oss) | MI 8 Lite | Android O | 内核 |
| [polaris-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/polaris-o-oss) | Mi MIX 2S | Android O | 内核 |
| [popsicle-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/popsicle-w-oss) | Xiaomi 17 / Xiaomi 17 Pro / Xiaomi 17 Pro Max | Android W | 内核 |
| [psyche-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/psyche-r-oss) | Mi 12X | Android R | 内核 |
| [pyxis-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/pyxis-p-oss) | MI CC 9, MI CC 9 Meitu Edition | Android P | 内核 |
| [raphael-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/raphael-p-oss) | Redmi K20 Pro | Android P | 内核 |
| [redwood-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/redwood-s-oss) | Redmi Note 12 Pro Speed, POCO X5 Pro 5G | Android S | 内核 |
| [rembrandt-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/rembrandt-s-oss) | Redmi K60E | Android S | 内核 |
| [riva-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/riva-n-oss) | Redmi 4A, Redmi 5, Redmi 5A | Android N | 内核 |
| [riva-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/riva-o-oss) | Redmi 5, Redmi 5A | Android O | 内核 |
| [rock-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/rock-u-oss) | POCO M5 / Redmi 11 Prime | Android U | 内核 |
| [rosemary-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/rosemary-r-oss) | Redmi Note 10S | Android R | 内核 |
| [ruan-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ruan-u-oss) | POCO Pad 5G / Redmi Pad Pro 5G | Android U | 内核 |
| [rubens-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/rubens-s-oss) | Redmi K50 | Android S | 内核 |
| [ruby-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ruby-s-oss) | Redmi Note12 Pro | Android S | 内核 |
| [sagit-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sagit-n-oss) | Mi 6, Mi MIX 2 | Android N | 内核 |
| [sagit-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sagit-o-oss) | Mi 6, Mi MIX 2 | Android O | 内核 |
| [sagit-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sagit-p-oss) | Mi 6, Mi MIX 2 | Android P | 内核 |
| [sakura-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sakura-o-oss) | Redmi 6Pro, Redmi 5Plus,Mi 5X | Android O | 内核 |
| [sakura-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sakura-p-oss) | Redmi 6Pro | Android P | 内核 |
| [santoni-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/santoni-n-oss) | Redmi 4X | Android N | 内核 |
| [scorpio-m-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/scorpio-m-oss) | Mi 5, Mi 5s, Mi 5s Plus, Mi MIX, Mi Note 2 | Android M | 内核 |
| [scorpio-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/scorpio-n-oss) | Mi 5, Mi 5s, Mi 5s Plus, Mi MIX, Mi Note 2 | Android N | 内核 |
| [scorpio-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/scorpio-o-oss) | Mi 5, Mi 5s, Mi 5s Plus, Mi MIX, Mi Note 2 | Android O | 内核 |
| [sea-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sea-t-oss) | Redmi Note 12S | Android T | 内核 |
| [selene-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/selene-r-oss) | Redmi 10 Prime | Android R | 内核 |
| [selene-r-oss-update](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/selene-r-oss-update) | Redmi 10 Prime | Android R | 内核 |
| [sheng-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sheng-u-oss) | Xiaomi Pad 6S Pro 12.4 | Android U | 内核 |
| [shennong-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/shennong-u-oss) | Xiaomi 14, Xiaomi 14 Pro | Android U | 内核 |
| [sirius-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sirius-o-oss) | Mi 8 SE | Android O | 内核 |
| [sirius-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sirius-q-oss) | MI 8SE, MI 9SE, MI CC 9, MI CC 9 Meitu Edition | Android Q | 内核 |
| [sky-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sky-t-oss) | Redmi Note 12R | Android T | 内核 |
| [socrates-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/socrates-t-oss) | Redmi K60 Pro | Android T | 内核 |
| [spark-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/spark-s-oss) | Redmi Pad SE 4G, Redmi Pad SE 8.7 4G | Android U | 内核 |
| [spark-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/spark-w-oss) | Redmi Pad SE 4G / Redmi Pad SE 8.7 4G | Android W | 内核 |
| [spes-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/spes-r-oss) | Redmi note 11 | Android R | 内核 |
| [spinel-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/spinel-v-oss) | REDMI Note 15 | Android U | 内核 |
| [spring-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/spring-v-oss) | Redmi 15 5G / Redmi Note 15R / POCO M7 Plus 5G | Android V | 内核 |
| [star-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/star-r-oss) | Mi 11 Lite 5G, Mi 11 Pro, Mi 11 Ultra, MIX FOLD | Android R | 内核 |
| [sunstone-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sunstone-u-oss) | Redmi Note 12 5G / Redmi Note 12 5G / Redmi Note 12R | Android U | 内核 |
| [surya-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/surya-q-oss) | Redmi POCO X3 | Android Q | 内核 |
| [sweet-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sweet-r-oss) | Redmi Note 10 Pro | Android R | 内核 |
| [sweet_k6a-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/sweet_k6a-r-oss) | Redmi Note 12 Pro | Android R | 内核 |
| [taoyao-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/taoyao-s-oss) | Xiaomi 12 Lite | Android S | 内核 |
| [thomas-kk-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/thomas-kk-oss) | Redmi 2 Standard | Android KK | 内核 |
| [tiare-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tiare-o-oss) | Redmi Go | Android O | 内核 |
| [tiffany-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tiffany-n-oss) | Mi 5X, Redmi 5 Plus | Android N | 内核 |
| [tissot-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tissot-n-oss) | Mi A1 | Android N | 内核 |
| [tissot-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tissot-o-oss) | Mi A1 | Android 8.0 | 内核 |
| [tissot-o-oss-8.1](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tissot-o-oss-8.1) | Mi A1 | Android 8.1 | 内核 |
| [tissot-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tissot-p-oss) | Mi A1 | Android P | 内核 |
| [toco-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/toco-q-oss) | MI Note 10 | Android Q | 内核 |
| [topaz-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/topaz-t-oss) | Redmi Note 12 | Android T | 内核 |
| [tornado-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tornado-v-oss) | Redmi 15C 5G / POCO C85 5G / REDMI 15C 5G / REDMI 15R 5G | Android V | 内核 |
| [tucana-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tucana-p-oss) | Mi CC9 Pro | Android P | 内核 |
| [tucana-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tucana-q-oss) | MI CC9 Pro | Android Q | 内核 |
| [tulip-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/tulip-p-oss) | Redmi Note 5, Redmi Note6 Pro, Mi 6X | Android P | 内核 |
| [uke-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/uke-v-oss) | Xiaomi Pad 7 | Android V | 内核 |
| [ulysse-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ulysse-n-oss) | Redmi Note 5A | Android N | 内核 |
| [umi-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/umi-q-oss) | Mi 10 Pro, Mi 10 | Android Q | 内核 |
| [vangogh-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/vangogh-q-oss) | Mi 10 Lite 5G, Mi 10 Lite Zoom | Android Q | 内核 |
| [vayu-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/vayu-r-oss) | Redmi POCO X3 Pro | Android R | 内核 |
| [venus-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/venus-r-oss) | Mi 11 | Android R | 内核 |
| [veux-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/veux-r-oss) | Redmi Note 11E Pro, Redmi Note 11 Pro 5G, Redmi Note 11 Pro+ 5G | Android R | 内核 |
| [vili-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/vili-r-oss) | Xiaomi 11T Pro | Android R | 内核 |
| [violet-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/violet-p-oss) | Redmi Note 7Pro | Android P | 内核 |
| [violet-q-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/violet-q-oss) | Redmi Note 7 Pro | Android Q | 内核 |
| [violin-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/violin-v-oss) | Xiaomi Pad 7S Pro 12.5 | Android V | 内核 |
| [viva-r-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/viva-r-oss) | Redmi Note 11 Pro | Android R | 内核 |
| [warm-u-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/warm-u-oss) | Redmi A4 5G / POCO C75 5G | Android U | 内核 |
| [warsaw-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/warsaw-w-oss) | REDMI K90 Ultra | Android W | 内核 |
| [whyred-n-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/whyred-n-oss) | Redmi Note 5 | Android N | 内核 |
| [whyred-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/whyred-o-oss) | Redmi Note 5, Redmi Note6 Pro, Mi 6X | Android O | 内核 |
| [willow-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/willow-p-oss) | Redmi Note 8T | Android P | 内核 |
| [xaga-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/xaga-s-oss) | Redmi Note 11T Pro | Android S | 内核 |
| [xuanyuan-v-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/xuanyuan-v-oss) | Xiaomi 15 Ultra | Android V | 内核 |
| [xun-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/xun-t-oss) | Redmi Pad SE | Android T | 内核 |
| [yili-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/yili-w-oss) | REDMI K Pad 2 | Android W | 内核 |
| [ysl-o-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ysl-o-oss) | Redmi S2 | Android O | 内核 |
| [ysl-p-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ysl-p-oss) | Redmi S2 | Android P | 内核 |
| [yudi-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/yudi-t-oss) | Xiaomi Pad 6 Max 14 | Android T | 内核 |
| [yuechu-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/yuechu-t-oss) | Xiaomi Civi3 | Android T | 内核 |
| [yunluo-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/yunluo-s-oss) | Redmi Pad | Android S | 内核 |
| [yupei-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/yupei-w-oss) | Xiaomi Pad 8 | Android W | 内核 |
| [zephyr-w-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/zephyr-w-oss) | REDMI Note 17 | Android W | 内核 |
| [zeus-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/zeus-s-oss) | Mi 12, Mi 12 Pro | Android S | 内核 |
| [zijin-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/zijin-s-oss) | Xiaomi Civi 1S | Android S | 内核 |
| [zircon-t-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/zircon-t-oss) | Redmi Note 13 Pro+ | Android T | 内核 |
| [ziyi-s-oss](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ziyi-s-oss) | Xiaomi civi2 | Android S | 内核 |

## 一加：官方组织全部 kernel 搜索结果

共 102 个仓库。平台字段与用途按仓库名称归类；具体机型和 GKI 属性需以所选分支为准。

| 平台 | 官方仓库地址 | 用途 |
| --- | --- | --- |
| MSM8974 | [android_kernel_oneplus_msm8974](https://github.com/OnePlusOSS/android_kernel_oneplus_msm8974) | 平台 / 设备内核 |
| MSM8994 | [android_kernel_oneplus_msm8994](https://github.com/OnePlusOSS/android_kernel_oneplus_msm8994) | 平台 / 设备内核 |
| MSM8996 | [android_kernel_oneplus_msm8996](https://github.com/OnePlusOSS/android_kernel_oneplus_msm8996) | 平台 / 设备内核 |
| MSM8998 | [android_kernel_oneplus_msm8998](https://github.com/OnePlusOSS/android_kernel_oneplus_msm8998) | 平台 / 设备内核 |
| MT6765 | [android_vendor_mediatek_kernel_modules_mt6765](https://github.com/OnePlusOSS/android_vendor_mediatek_kernel_modules_mt6765) | 厂商模块 / 驱动 / 设备树 |
| MT6765 | [android_kernel_4.19_oneplus_mt6765](https://github.com/OnePlusOSS/android_kernel_4.19_oneplus_mt6765) | 平台 / 设备内核 |
| MT6789 | [android_kernel_modules_oneplus_mt6789](https://github.com/OnePlusOSS/android_kernel_modules_oneplus_mt6789) | 厂商模块 / 驱动 / 设备树 |
| MT6789 | [android_kernel_oneplus_mt6789](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6789) | 平台 / 设备内核 |
| MT6833 | [android_kernel_modules_oneplus_mt6833](https://github.com/OnePlusOSS/android_kernel_modules_oneplus_mt6833) | 厂商模块 / 驱动 / 设备树 |
| MT6833 | [android_kernel_oneplus_mt6833](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6833) | 平台 / 设备内核 |
| MT6835 | [android_kernel_modules_and_devicetree_oneplus_mt6835](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_mt6835) | 厂商模块 / 驱动 / 设备树 |
| MT6835 | [android_kernel_oneplus_mt6835](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6835) | 平台 / 设备内核 |
| MT6877 | [android_kernel_modules_oneplus_mt6877](https://github.com/OnePlusOSS/android_kernel_modules_oneplus_mt6877) | 厂商模块 / 驱动 / 设备树 |
| MT6877 | [android_vendor_mediatek_kernel_modules_mt6877](https://github.com/OnePlusOSS/android_vendor_mediatek_kernel_modules_mt6877) | 厂商模块 / 驱动 / 设备树 |
| MT6877 | [android_kernel_oneplus_mt6877](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6877) | 平台 / 设备内核 |
| MT6878 | [android_kernel_modules_and_devicetree_oneplus_mt6878](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_mt6878) | 厂商模块 / 驱动 / 设备树 |
| MT6878 | [android_kernel_oneplus_mt6878](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6878) | 平台 / 设备内核 |
| MT6893 | [android_vendor_mediatek_kernel_modules_mt6893](https://github.com/OnePlusOSS/android_vendor_mediatek_kernel_modules_mt6893) | 厂商模块 / 驱动 / 设备树 |
| MT6893 | [android_kernel_oneplus_mt6893](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6893) | 平台 / 设备内核 |
| MT6895 | [android_vendor_mediatek_kernel_modules_mt6895](https://github.com/OnePlusOSS/android_vendor_mediatek_kernel_modules_mt6895) | 厂商模块 / 驱动 / 设备树 |
| MT6895 | [android_kernel_5.10_oneplus_mt6895](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895) | 平台 / 设备内核 |
| MT6897 | [android_kernel_modules_and_devicetree_oneplus_mt6897](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_mt6897) | 厂商模块 / 驱动 / 设备树 |
| MT6897 | [android_kernel_oneplus_mt6897](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6897) | 平台 / 设备内核 |
| MT6983 | [android_kernel_modules_oneplus_mt6983](https://github.com/OnePlusOSS/android_kernel_modules_oneplus_mt6983) | 厂商模块 / 驱动 / 设备树 |
| MT6983 | [android_kernel_5.10_oneplus_mt6983](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6983) | 平台 / 设备内核 |
| MT6989 | [android_kernel_modules_and_devicetree_oneplus_mt6989](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_mt6989) | 厂商模块 / 驱动 / 设备树 |
| MT6989 | [android_kernel_oneplus_mt6989](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6989) | 平台 / 设备内核 |
| MT6991 | [android_kernel_modules_and_devicetree_oneplus_mt6991](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_mt6991) | 厂商模块 / 驱动 / 设备树 |
| MT6991 | [android_kernel_oneplus_mt6991](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6991) | 平台 / 设备内核 |
| MT6993 | [android_kernel_modules_and_devicetree_oneplus_mt6993](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_mt6993) | 厂商模块 / 驱动 / 设备树 |
| MT6993 | [android_kernel_oneplus_mt6993](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6993) | 平台 / 设备内核 |
| SDM845 | [android_kernel_oneplus_sdm845_techpack_audio](https://github.com/OnePlusOSS/android_kernel_oneplus_sdm845_techpack_audio) | 厂商模块 / 驱动 / 设备树 |
| SDM845 | [android_kernel_oneplus_sdm845](https://github.com/OnePlusOSS/android_kernel_oneplus_sdm845) | 平台 / 设备内核 |
| SM4250 | [android_vendor_qcom_opensource_audio_kernel_sm4250](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm4250) | 厂商模块 / 驱动 / 设备树 |
| SM4250 | [android_kernel_oneplus_sm4250](https://github.com/OnePlusOSS/android_kernel_oneplus_sm4250) | 平台 / 设备内核 |
| SM4350 | [android_kernel_modules_and_devicetree_oneplus_sm4350](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm4350) | 厂商模块 / 驱动 / 设备树 |
| SM4350 | [android_vendor_qcom_opensource_audio_kernel_sm4350](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm4350) | 厂商模块 / 驱动 / 设备树 |
| SM4350 | [android_kernel_oneplus_sm4350](https://github.com/OnePlusOSS/android_kernel_oneplus_sm4350) | 平台 / 设备内核 |
| SM6350 | [android_vendor_qcom_opensource_audio_kernel_sm6350](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm6350) | 厂商模块 / 驱动 / 设备树 |
| SM6350 | [android_kernel_oneplus_sm6350](https://github.com/OnePlusOSS/android_kernel_oneplus_sm6350) | 平台 / 设备内核 |
| SM6375 | [android_kernel_common_oneplus_sm6375](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm6375) | common 公共内核 |
| SM6375 | [android_kernel_modules_and_devicetree_oneplus_sm6375](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm6375) | 厂商模块 / 驱动 / 设备树 |
| SM6375 | [android_kernel_msm-5.4_oneplus_sm6375](https://github.com/OnePlusOSS/android_kernel_msm-5.4_oneplus_sm6375) | 平台 / 设备内核 |
| SM6375 | [android_kernel_oneplus_sm6375](https://github.com/OnePlusOSS/android_kernel_oneplus_sm6375) | 平台 / 设备内核 |
| SM7225 | [android_kernel_modules_and_devicetree_oneplus_sm7225](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm7225) | 厂商模块 / 驱动 / 设备树 |
| SM7225 | [android_vendor_qcom_opensource_audio_kernel_sm7225](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm7225) | 厂商模块 / 驱动 / 设备树 |
| SM7225 | [android_kernel_oneplus_sm7225](https://github.com/OnePlusOSS/android_kernel_oneplus_sm7225) | 平台 / 设备内核 |
| SM7250 | [android_kernel_modules_and_devicetree_oneplus_sm7250](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm7250) | 厂商模块 / 驱动 / 设备树 |
| SM7250 | [android_vendor_qcom_opensource_audio_kernel_sm7250](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm7250) | 厂商模块 / 驱动 / 设备树 |
| SM7250 | [android_kernel_oneplus_sm7250](https://github.com/OnePlusOSS/android_kernel_oneplus_sm7250) | 平台 / 设备内核 |
| SM7325 | [android_kernel_modules_and_devicetree_oneplus_sm7325](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm7325) | 厂商模块 / 驱动 / 设备树 |
| SM7325 | [android_kernel_oneplus_sm7325](https://github.com/OnePlusOSS/android_kernel_oneplus_sm7325) | 平台 / 设备内核 |
| SM7550 | [android_kernel_common_oneplus_sm7550](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm7550) | common 公共内核 |
| SM7550 | [android_kernel_modules_and_devicetree_oneplus_sm7550](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm7550) | 厂商模块 / 驱动 / 设备树 |
| SM7550 | [android_kernel_oneplus_sm7550](https://github.com/OnePlusOSS/android_kernel_oneplus_sm7550) | 平台 / 设备内核 |
| SM7635 | [android_kernel_common_oneplus_sm7635](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm7635) | common 公共内核 |
| SM7635 | [android_kernel_modules_and_devicetree_oneplus_sm7635](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm7635) | 厂商模块 / 驱动 / 设备树 |
| SM7635 | [android_kernel_oneplus_sm7635](https://github.com/OnePlusOSS/android_kernel_oneplus_sm7635) | 平台 / 设备内核 |
| SM7675 | [android_kernel_common_oneplus_sm7675](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm7675) | common 公共内核 |
| SM7675 | [android_kernel_modules_and_devicetree_oneplus_sm7675](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm7675) | 厂商模块 / 驱动 / 设备树 |
| SM7675 | [android_kernel_oneplus_sm7675](https://github.com/OnePlusOSS/android_kernel_oneplus_sm7675) | 平台 / 设备内核 |
| SM8150 | [android_kernel_modules_and_devicetree_oneplus_sm8150](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8150) | 厂商模块 / 驱动 / 设备树 |
| SM8150 | [android_vendor_qcom_opensource_audio_kernel_sm8150](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm8150) | 厂商模块 / 驱动 / 设备树 |
| SM8150 | [android_kernel_oneplus_sm8150](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8150) | 平台 / 设备内核 |
| SM8250 | [android_kernel_modules_and_devicetree_oneplus_sm8250](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8250) | 厂商模块 / 驱动 / 设备树 |
| SM8250 | [android_vendor_qcom_opensource_audio_kernel_sm8250](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm8250) | 厂商模块 / 驱动 / 设备树 |
| SM8250 | [android_kernel_oneplus_sm8250](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8250) | 平台 / 设备内核 |
| SM8350 | [android_kernel_modules_and_devicetree_oneplus_sm8350](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8350) | 厂商模块 / 驱动 / 设备树 |
| SM8350 | [android_vendor_qcom_opensource_audio_kernel_sm8350](https://github.com/OnePlusOSS/android_vendor_qcom_opensource_audio_kernel_sm8350) | 厂商模块 / 驱动 / 设备树 |
| SM8350 | [android_kernel_oneplus_sm8350](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8350) | 平台 / 设备内核 |
| SM8450 | [android_kernel_common_oneplus_sm8450](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8450) | common 公共内核 |
| SM8450 | [android_kernel_modules_and_devicetree_oneplus_sm8450](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8450) | 厂商模块 / 驱动 / 设备树 |
| SM8450 | [android_kernel_oneplus_sm8450](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8450) | 平台 / 设备内核 |
| SM8475 | [android_kernel_common_oneplus_sm8475](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8475) | common 公共内核 |
| SM8475 | [android_kernel_modules_and_devicetree_oneplus_sm8475](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8475) | 厂商模块 / 驱动 / 设备树 |
| SM8475 | [android_kernel_oneplus_sm8475](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8475) | 平台 / 设备内核 |
| SM8550 | [android_kernel_common_oneplus_sm8550](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8550) | common 公共内核 |
| SM8550 | [android_kernel_modules_and_devicetree_oneplus_sm8550](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8550) | 厂商模块 / 驱动 / 设备树 |
| SM8550 | [android_kernel_oneplus_sm8550](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8550) | 平台 / 设备内核 |
| SM8635 | [android_kernel_common_oneplus_sm8635](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8635) | common 公共内核 |
| SM8635 | [android_kernel_modules_and_devicetree_oneplus_sm8635](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8635) | 厂商模块 / 驱动 / 设备树 |
| SM8635 | [android_kernel_oneplus_sm8635](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8635) | 平台 / 设备内核 |
| SM8650 | [android_kernel_common_oneplus_sm8650](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8650) | common 公共内核 |
| SM8650 | [android_kernel_modules_and_devicetree_oneplus_sm8650](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650) | 厂商模块 / 驱动 / 设备树 |
| SM8650 | [android_kernel_oneplus_sm8650](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8650) | 平台 / 设备内核 |
| SM8735 | [android_kernel_common_oneplus_sm8735](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8735) | common 公共内核 |
| SM8735 | [android_kernel_modules_and_devicetree_oneplus_sm8735](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8735) | 厂商模块 / 驱动 / 设备树 |
| SM8735 | [android_kernel_oneplus_sm8735](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8735) | 平台 / 设备内核 |
| SM8750 | [android_kernel_common_oneplus_sm8750](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8750) | common 公共内核 |
| SM8750 | [android_kernel_modules_and_devicetree_oneplus_sm8750](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8750) | 厂商模块 / 驱动 / 设备树 |
| SM8750 | [android_kernel_oneplus_sm8750](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8750) | 平台 / 设备内核 |
| SM8845 | [android_kernel_common_oneplus_sm8845](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8845) | common 公共内核 |
| SM8845 | [android_kernel_modules_and_devicetree_oneplus_sm8845](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8845) | 厂商模块 / 驱动 / 设备树 |
| SM8845 | [android_kernel_oneplus_sm8845](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8845) | 平台 / 设备内核 |
| SM8850 | [android_kernel_common_oneplus_sm8850](https://github.com/OnePlusOSS/android_kernel_common_oneplus_sm8850) | common 公共内核 |
| SM8850 | [android_kernel_modules_and_devicetree_oneplus_sm8850](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8850) | 厂商模块 / 驱动 / 设备树 |
| SM8850 | [android_kernel_oneplus_sm8850](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8850) | 平台 / 设备内核 |
| SW5100 | [android_kernel_modules_and_devicetree_oneplus_sw5100](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sw5100) | 厂商模块 / 驱动 / 设备树 |
| SW5100 | [android_kernel_oneplus_sw5100](https://github.com/OnePlusOSS/android_kernel_oneplus_sw5100) | 平台 / 设备内核 |
| 未从仓库名确定 | [android_vendor_oneplus_opensource_kernel](https://github.com/OnePlusOSS/android_vendor_oneplus_opensource_kernel) | 厂商组件 |
| 未从仓库名确定 | [android_kernel_oneplus_one](https://github.com/OnePlusOSS/android_kernel_oneplus_one) | 平台 / 设备内核 |
| 未从仓库名确定 | [kernel_manifest](https://github.com/OnePlusOSS/kernel_manifest) | 构建 manifest |

## OPPO：官方组织全部 kernel 搜索结果

共 154 个仓库。平台字段与用途按仓库名称归类；具体机型和 GKI 属性需以所选分支为准。

| 平台 | 官方仓库地址 | 用途 |
| --- | --- | --- |
| MT6765 | [android_kernel_modules_oppo_mt6765](https://github.com/oppo-source/android_kernel_modules_oppo_mt6765) | 厂商模块 / 驱动 / 设备树 |
| MT6765 | [android_kernel_oppo_mt6765](https://github.com/oppo-source/android_kernel_oppo_mt6765) | 平台 / 设备内核 |
| MT6769 | [android_kernel_modules_oppo_mt6769](https://github.com/oppo-source/android_kernel_modules_oppo_mt6769) | 厂商模块 / 驱动 / 设备树 |
| MT6769 | [android_kernel_oppo_mt6769](https://github.com/oppo-source/android_kernel_oppo_mt6769) | 平台 / 设备内核 |
| MT6771 | [android_kernel_modules_oppo_mt6771](https://github.com/oppo-source/android_kernel_modules_oppo_mt6771) | 厂商模块 / 驱动 / 设备树 |
| MT6771 | [android_kernel_oppo_mt6771](https://github.com/oppo-source/android_kernel_oppo_mt6771) | 平台 / 设备内核 |
| MT6779 | [android_kernel_modules_oppo_mt6779](https://github.com/oppo-source/android_kernel_modules_oppo_mt6779) | 厂商模块 / 驱动 / 设备树 |
| MT6779 | [android_kernel_oppo_mt6779](https://github.com/oppo-source/android_kernel_oppo_mt6779) | 平台 / 设备内核 |
| MT6789 | [android_kernel_modules_oppo_mt6789](https://github.com/oppo-source/android_kernel_modules_oppo_mt6789) | 厂商模块 / 驱动 / 设备树 |
| MT6789 | [android_kernel_oppo_mt6789](https://github.com/oppo-source/android_kernel_oppo_mt6789) | 平台 / 设备内核 |
| MT6833 | [android_kernel_modules_oppo_mt6833](https://github.com/oppo-source/android_kernel_modules_oppo_mt6833) | 厂商模块 / 驱动 / 设备树 |
| MT6833 | [android_kernel_oppo_mt6833](https://github.com/oppo-source/android_kernel_oppo_mt6833) | 平台 / 设备内核 |
| MT6835 | [android_kernel_modules_oppo_mt6835](https://github.com/oppo-source/android_kernel_modules_oppo_mt6835) | 厂商模块 / 驱动 / 设备树 |
| MT6835 | [android_kernel_oppo_mt6835](https://github.com/oppo-source/android_kernel_oppo_mt6835) | 平台 / 设备内核 |
| MT6877 | [android_kernel_modules_oppo_mt6877](https://github.com/oppo-source/android_kernel_modules_oppo_mt6877) | 厂商模块 / 驱动 / 设备树 |
| MT6877 | [android_kernel_oppo_mt6877](https://github.com/oppo-source/android_kernel_oppo_mt6877) | 平台 / 设备内核 |
| MT6878 | [android_kernel_modules_oppo_mt6878](https://github.com/oppo-source/android_kernel_modules_oppo_mt6878) | 厂商模块 / 驱动 / 设备树 |
| MT6878 | [android_kernel_oppo_mt6878](https://github.com/oppo-source/android_kernel_oppo_mt6878) | 平台 / 设备内核 |
| MT6889 | [android_kernel_modules_and_devicetree_oppo_mt6889](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_mt6889) | 厂商模块 / 驱动 / 设备树 |
| MT6889 | [android_kernel_oppo_mt6889](https://github.com/oppo-source/android_kernel_oppo_mt6889) | 平台 / 设备内核 |
| MT6893 | [android_kernel_modules_oppo_mt6893](https://github.com/oppo-source/android_kernel_modules_oppo_mt6893) | 厂商模块 / 驱动 / 设备树 |
| MT6893 | [android_kernel_4.14_oppo_mt6893](https://github.com/oppo-source/android_kernel_4.14_oppo_mt6893) | 平台 / 设备内核 |
| MT6893 | [android_kernel_oppo_mt6893](https://github.com/oppo-source/android_kernel_oppo_mt6893) | 平台 / 设备内核 |
| MT6895 | [android_kernel_modules_oppo_mt6895](https://github.com/oppo-source/android_kernel_modules_oppo_mt6895) | 厂商模块 / 驱动 / 设备树 |
| MT6895 | [android_kernel_oppo_mt6895](https://github.com/oppo-source/android_kernel_oppo_mt6895) | 平台 / 设备内核 |
| MT6896 | [android_kernel_modules_oppo_mt6896](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896) | 厂商模块 / 驱动 / 设备树 |
| MT6896 | [android_kernel_oppo_mt6896](https://github.com/oppo-source/android_kernel_oppo_mt6896) | 平台 / 设备内核 |
| MT6897 | [android_kernel_modules_and_devicetree_oppo_mt6897](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_mt6897) | 厂商模块 / 驱动 / 设备树 |
| MT6897 | [android_kernel_oppo_mt6897](https://github.com/oppo-source/android_kernel_oppo_mt6897) | 平台 / 设备内核 |
| MT6899 | [android_kernel_modules_and_devicetree_oppo_mt6899](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_mt6899) | 厂商模块 / 驱动 / 设备树 |
| MT6899 | [android_kernel_oppo_mt6899](https://github.com/oppo-source/android_kernel_oppo_mt6899) | 平台 / 设备内核 |
| MT6983 | [android_kernel_modules_oppo_mt6983](https://github.com/oppo-source/android_kernel_modules_oppo_mt6983) | 厂商模块 / 驱动 / 设备树 |
| MT6983 | [android_kernel_5.10_oppo_mt6983](https://github.com/oppo-source/android_kernel_5.10_oppo_mt6983) | 平台 / 设备内核 |
| MT6985 | [android_kernel_modules_oppo_mt6985](https://github.com/oppo-source/android_kernel_modules_oppo_mt6985) | 厂商模块 / 驱动 / 设备树 |
| MT6985 | [android_kernel_oppo_mt6985](https://github.com/oppo-source/android_kernel_oppo_mt6985) | 平台 / 设备内核 |
| MT6989 | [android_kernel_modules_oppo_mt6989](https://github.com/oppo-source/android_kernel_modules_oppo_mt6989) | 厂商模块 / 驱动 / 设备树 |
| MT6989 | [android_kernel_oppo_mt6989](https://github.com/oppo-source/android_kernel_oppo_mt6989) | 平台 / 设备内核 |
| MT6991 | [android_kernel_modules_and_devicetree_oppo_mt6991](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_mt6991) | 厂商模块 / 驱动 / 设备树 |
| MT6991 | [android_kernel_oppo_mt6991](https://github.com/oppo-source/android_kernel_oppo_mt6991) | 平台 / 设备内核 |
| MT6993 | [android_kernel_modules_and_devicetree_oppo_mt6993](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_mt6993) | 厂商模块 / 驱动 / 设备树 |
| MT6993 | [android_kernel_oppo_mt6993](https://github.com/oppo-source/android_kernel_oppo_mt6993) | 平台 / 设备内核 |
| MTK（未指定单一 SoC） | [android_kernel_modules_oppo_mtk5g](https://github.com/oppo-source/android_kernel_modules_oppo_mtk5g) | 厂商模块 / 驱动 / 设备树 |
| MTK（未指定单一 SoC） | [android_kernel_modules_oppo_mtk_4.19](https://github.com/oppo-source/android_kernel_modules_oppo_mtk_4.19) | 厂商模块 / 驱动 / 设备树 |
| MTK（未指定单一 SoC） | [mediatek_kernel_modules](https://github.com/oppo-source/mediatek_kernel_modules) | 厂商模块 / 驱动 / 设备树 |
| MTK（未指定单一 SoC） | [android_kernel_4.14_oppo_mtk5g](https://github.com/oppo-source/android_kernel_4.14_oppo_mtk5g) | 平台 / 设备内核 |
| MTK（未指定单一 SoC） | [android_kernel_oppo_mtk_4.19](https://github.com/oppo-source/android_kernel_oppo_mtk_4.19) | 平台 / 设备内核 |
| SDM710 | [android_kernel_modules_and_devicetree_oppo_sdm710](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sdm710) | 厂商模块 / 驱动 / 设备树 |
| SDM710 | [android_kernel_oppo_sdm710](https://github.com/oppo-source/android_kernel_oppo_sdm710) | 平台 / 设备内核 |
| SDM845 | [android_kernel_modules_and_devicetree_oppo_sdm845](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sdm845) | 厂商模块 / 驱动 / 设备树 |
| SDM845 | [android_kernel_oppo_sdm845](https://github.com/oppo-source/android_kernel_oppo_sdm845) | 平台 / 设备内核 |
| SM4250 | [android_kernel_modules_and_devicetree_oppo_sm4250](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm4250) | 厂商模块 / 驱动 / 设备树 |
| SM4250 | [android_kernel_oppo_sm4250](https://github.com/oppo-source/android_kernel_oppo_sm4250) | 平台 / 设备内核 |
| SM4350 | [android_kernel_modules_oppo_sm4350](https://github.com/oppo-source/android_kernel_modules_oppo_sm4350) | 厂商模块 / 驱动 / 设备树 |
| SM4350 | [android_kernel_oppo_sm4350](https://github.com/oppo-source/android_kernel_oppo_sm4350) | 平台 / 设备内核 |
| SM6115 | [android_kernel_common_oppo_sm6115](https://github.com/oppo-source/android_kernel_common_oppo_sm6115) | common 公共内核 |
| SM6115 | [android_kernel_modules_and_devicetree_oppo_sm6115](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm6115) | 厂商模块 / 驱动 / 设备树 |
| SM6115 | [android_kernel_oppo_sm6115](https://github.com/oppo-source/android_kernel_oppo_sm6115) | 平台 / 设备内核 |
| SM6125 | [android_kernel_modules_and_devicetree_oppo_sm6125](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm6125) | 厂商模块 / 驱动 / 设备树 |
| SM6125 | [android_kernel_oppo_sm6125](https://github.com/oppo-source/android_kernel_oppo_sm6125) | 平台 / 设备内核 |
| SM6225 | [android_kernel_common_oppo_sm6225](https://github.com/oppo-source/android_kernel_common_oppo_sm6225) | common 公共内核 |
| SM6225 | [android_kernel_modules_and_devicetree_oppo_sm6225](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm6225) | 厂商模块 / 驱动 / 设备树 |
| SM6225 | [android_kernel_oppo_sm6225](https://github.com/oppo-source/android_kernel_oppo_sm6225) | 平台 / 设备内核 |
| SM6375 | [android_kernel_common_oppo_sm6375](https://github.com/oppo-source/android_kernel_common_oppo_sm6375) | common 公共内核 |
| SM6375 | [android_kernel_modules_and_devicetree_oppo_sm6375](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm6375) | 厂商模块 / 驱动 / 设备树 |
| SM6375 | [android_kernel_oppo_sm6375](https://github.com/oppo-source/android_kernel_oppo_sm6375) | 平台 / 设备内核 |
| SM6450 | [android_kernel_common_oppo_sm6450](https://github.com/oppo-source/android_kernel_common_oppo_sm6450) | common 公共内核 |
| SM6450 | [android_kernel_modules_and_devicetree_oppo_sm6450](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm6450) | 厂商模块 / 驱动 / 设备树 |
| SM6450 | [android_kernel_oppo_sm6450](https://github.com/oppo-source/android_kernel_oppo_sm6450) | 平台 / 设备内核 |
| SM6650 | [android_kernel_modules_and_devicetree_oppo_sm6650](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm6650) | 厂商模块 / 驱动 / 设备树 |
| SM6650 | [android_kernel_oppo_sm6650](https://github.com/oppo-source/android_kernel_oppo_sm6650) | 平台 / 设备内核 |
| SM7150 | [android_kernel_modules_and_devicetree_oppo_sm7150](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm7150) | 厂商模块 / 驱动 / 设备树 |
| SM7150 | [android_kernel_oppo_sm7150](https://github.com/oppo-source/android_kernel_oppo_sm7150) | 平台 / 设备内核 |
| SM7225 | [android_kernel_modules_and_devicetree_oppo_sm7225](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm7225) | 厂商模块 / 驱动 / 设备树 |
| SM7225 | [android_kernel_oppo_sm7225](https://github.com/oppo-source/android_kernel_oppo_sm7225) | 平台 / 设备内核 |
| SM7250 | [android_kernel_modules_and_devicetree_oppo_sm7250](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm7250) | 厂商模块 / 驱动 / 设备树 |
| SM7250 | [android_kernel_oppo_sm7250](https://github.com/oppo-source/android_kernel_oppo_sm7250) | 平台 / 设备内核 |
| SM7325 | [android_kernel_modules_and_devicetree_oppo_sm7325](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm7325) | 厂商模块 / 驱动 / 设备树 |
| SM7325 | [android_kernel_oppo_sm7325](https://github.com/oppo-source/android_kernel_oppo_sm7325) | 平台 / 设备内核 |
| SM7450 | [android_kernel_modules_and_devicetree_oppo_sm7450](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm7450) | 厂商模块 / 驱动 / 设备树 |
| SM7450 | [android_kernel_oppo_sm7450](https://github.com/oppo-source/android_kernel_oppo_sm7450) | 平台 / 设备内核 |
| SM7550 | [android_kernel_common_oppo_sm7550](https://github.com/oppo-source/android_kernel_common_oppo_sm7550) | common 公共内核 |
| SM7550 | [android_kernel_modules_and_devicetree_oppo_sm7550](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm7550) | 厂商模块 / 驱动 / 设备树 |
| SM7550 | [android_kernel_oppo_sm7550](https://github.com/oppo-source/android_kernel_oppo_sm7550) | 平台 / 设备内核 |
| SM7750 | [android_kernel_common_oppo_sm7750](https://github.com/oppo-source/android_kernel_common_oppo_sm7750) | common 公共内核 |
| SM7750 | [android_kernel_modules_and_devicetree_oppo_sm7750](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm7750) | 厂商模块 / 驱动 / 设备树 |
| SM7750 | [android_kernel_oppo_sm7750](https://github.com/oppo-source/android_kernel_oppo_sm7750) | 平台 / 设备内核 |
| SM8150 | [android_kernel_modules_and_devicetree_oppo_sm8150](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8150) | 厂商模块 / 驱动 / 设备树 |
| SM8150 | [android_kernel_oppo_sm8150](https://github.com/oppo-source/android_kernel_oppo_sm8150) | 平台 / 设备内核 |
| SM8250 | [android_kernel_modules_and_devicetree_oppo_sm8250](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8250) | 厂商模块 / 驱动 / 设备树 |
| SM8250 | [android_kernel_oppo_sm8250](https://github.com/oppo-source/android_kernel_oppo_sm8250) | 平台 / 设备内核 |
| SM8350 | [android_kernel_modules_and_devicetree_oppo_sm8350](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8350) | 厂商模块 / 驱动 / 设备树 |
| SM8350 | [android_kernel_oppo_sm8350](https://github.com/oppo-source/android_kernel_oppo_sm8350) | 平台 / 设备内核 |
| SM8450 | [android_kernel_common_oppo_sm8450](https://github.com/oppo-source/android_kernel_common_oppo_sm8450) | common 公共内核 |
| SM8450 | [android_kernel_modules_and_devicetree_oppo_sm8450](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8450) | 厂商模块 / 驱动 / 设备树 |
| SM8450 | [android_kernel_oppo_sm8450](https://github.com/oppo-source/android_kernel_oppo_sm8450) | 平台 / 设备内核 |
| SM8475 | [android_kernel_common_oppo_sm8475](https://github.com/oppo-source/android_kernel_common_oppo_sm8475) | common 公共内核 |
| SM8475 | [android_kernel_modules_and_devicetree_oppo_sm8475](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8475) | 厂商模块 / 驱动 / 设备树 |
| SM8475 | [android_kernel_oppo_sm8475](https://github.com/oppo-source/android_kernel_oppo_sm8475) | 平台 / 设备内核 |
| SM8550 | [android_kernel_common_oppo_sm8550](https://github.com/oppo-source/android_kernel_common_oppo_sm8550) | common 公共内核 |
| SM8550 | [android_kernel_modules_and_devicetree_oppo_sm8550](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8550) | 厂商模块 / 驱动 / 设备树 |
| SM8550 | [android_kernel_oppo_sm8550](https://github.com/oppo-source/android_kernel_oppo_sm8550) | 平台 / 设备内核 |
| SM8650 | [android_kernel_common_oppo_sm8650](https://github.com/oppo-source/android_kernel_common_oppo_sm8650) | common 公共内核 |
| SM8650 | [android_kernel_modules_and_devicetree_oppo_sm8650](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8650) | 厂商模块 / 驱动 / 设备树 |
| SM8650 | [android_kernel_oppo_sm8650](https://github.com/oppo-source/android_kernel_oppo_sm8650) | 平台 / 设备内核 |
| SM8735 | [android_kernel_common_oppo_sm8735](https://github.com/oppo-source/android_kernel_common_oppo_sm8735) | common 公共内核 |
| SM8735 | [android_kernel_modules_and_devicetree_oppo_sm8735](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8735) | 厂商模块 / 驱动 / 设备树 |
| SM8735 | [android_kernel_oppo_sm8735](https://github.com/oppo-source/android_kernel_oppo_sm8735) | 平台 / 设备内核 |
| SM8750 | [android_kernel_common_oppo_sm8750](https://github.com/oppo-source/android_kernel_common_oppo_sm8750) | common 公共内核 |
| SM8750 | [android_kernel_modules_and_devicetree_oppo_sm8750](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8750) | 厂商模块 / 驱动 / 设备树 |
| SM8750 | [android_kernel_oppo_sm8750](https://github.com/oppo-source/android_kernel_oppo_sm8750) | 平台 / 设备内核 |
| SM8845 | [android_kernel_common_oppo_sm8845](https://github.com/oppo-source/android_kernel_common_oppo_sm8845) | common 公共内核 |
| SM8845 | [android_kernel_modules_and_devicetree_oppo_sm8845](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8845) | 厂商模块 / 驱动 / 设备树 |
| SM8845 | [android_kernel_oppo_sm8845](https://github.com/oppo-source/android_kernel_oppo_sm8845) | 平台 / 设备内核 |
| SM8850 | [android_kernel_common_oppo_sm8850](https://github.com/oppo-source/android_kernel_common_oppo_sm8850) | common 公共内核 |
| SM8850 | [android_kernel_modules_and_devicetree_oppo_sm8850](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_sm8850) | 厂商模块 / 驱动 / 设备树 |
| SM8850 | [android_kernel_oppo_sm8850](https://github.com/oppo-source/android_kernel_oppo_sm8850) | 平台 / 设备内核 |
| UMS9230 | [android_kernel_modules_and_devicetree_oppo_ums9230](https://github.com/oppo-source/android_kernel_modules_and_devicetree_oppo_ums9230) | 厂商模块 / 驱动 / 设备树 |
| UMS9230 | [android_kernel_oppo_ums9230](https://github.com/oppo-source/android_kernel_oppo_ums9230) | 平台 / 设备内核 |
| 未从仓库名确定 | [platform_vendor_opensource_audio-kernel](https://github.com/oppo-source/platform_vendor_opensource_audio-kernel) | 厂商模块 / 驱动 / 设备树 |
| 未从仓库名确定 | [platform_vendor_opensource_data-kernel](https://github.com/oppo-source/platform_vendor_opensource_data-kernel) | 厂商模块 / 驱动 / 设备树 |
| 未从仓库名确定 | [R17Pro-9.0-audio-kernel](https://github.com/oppo-source/R17Pro-9.0-audio-kernel) | 厂商模块 / 驱动 / 设备树 |
| 未从仓库名确定 | [Reno-Ace-10.0-audio-kernel](https://github.com/oppo-source/Reno-Ace-10.0-audio-kernel) | 厂商模块 / 驱动 / 设备树 |
| 未从仓库名确定 | [Reno-android-vendor-qcom-audio-kernel](https://github.com/oppo-source/Reno-android-vendor-qcom-audio-kernel) | 厂商模块 / 驱动 / 设备树 |
| 未从仓库名确定 | [A1k-9.0-kernel-source](https://github.com/oppo-source/A1k-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [A3-8.1-kernel-source](https://github.com/oppo-source/A3-8.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [A5S-8.1-kernel-source](https://github.com/oppo-source/A5S-8.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [A7-8.1-kernel-source](https://github.com/oppo-source/A7-8.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [A9-2020-9.0-A5-2020-9.0-kernel-source](https://github.com/oppo-source/A9-2020-9.0-A5-2020-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [AX5-8.1-kernel-source](https://github.com/oppo-source/AX5-8.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [AX7-8.1-kernel-source](https://github.com/oppo-source/AX7-8.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Find5-4.2-kernel-source](https://github.com/oppo-source/Find5-4.2-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Find7-4.3-kernel-source](https://github.com/oppo-source/Find7-4.3-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Find7-5.0-kernel-source](https://github.com/oppo-source/Find7-5.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Find7-5.1-kernel-source](https://github.com/oppo-source/Find7-5.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [FindX-8.1-kernel-source](https://github.com/oppo-source/FindX-8.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [kernel-4.19_audio](https://github.com/oppo-source/kernel-4.19_audio) | 平台 / 设备内核 |
| 未从仓库名确定 | [kernel_msm-4.19](https://github.com/oppo-source/kernel_msm-4.19) | 平台 / 设备内核 |
| 未从仓库名确定 | [N1-4.2-kernel-source](https://github.com/oppo-source/N1-4.2-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [N3-4.4-kernel-source](https://github.com/oppo-source/N3-4.4-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Neo5-kernel-source](https://github.com/oppo-source/Neo5-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [R15Pro-9.0-kernel-source](https://github.com/oppo-source/R15Pro-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [R17Pro-9.0-kernel-source](https://github.com/oppo-source/R17Pro-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [R5-4.4-kernel-source](https://github.com/oppo-source/R5-4.4-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [R7f-4.4-kernel-source](https://github.com/oppo-source/R7f-4.4-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [R7plus-5.1-kernel-source](https://github.com/oppo-source/R7plus-5.1-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Reno-10x-Zoom-9.0-kernel-source](https://github.com/oppo-source/Reno-10x-Zoom-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Reno-5G-9.0-kernel-source](https://github.com/oppo-source/Reno-5G-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Reno-9.0-kernel-source](https://github.com/oppo-source/Reno-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Reno10X-RenoAce-10.0-kernel-source](https://github.com/oppo-source/Reno10X-RenoAce-10.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Reno2-9.0-kernel-source](https://github.com/oppo-source/Reno2-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [Reno2_Z_9.0_kernel-source](https://github.com/oppo-source/Reno2_Z_9.0_kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [RenoZ-9.0-kernel-source](https://github.com/oppo-source/RenoZ-9.0-kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [RenoZ_9.0_kernel-source](https://github.com/oppo-source/RenoZ_9.0_kernel-source) | 平台 / 设备内核 |
| 未从仓库名确定 | [RX17Neo-9.0-kernel-source](https://github.com/oppo-source/RX17Neo-9.0-kernel-source) | 平台 / 设备内核 |

## 官方构建入口

- 一加构建 manifest：[OnePlusOSS/kernel_manifest](https://github.com/OnePlusOSS/kernel_manifest)。
- Google 内核构建文档：[Building kernels](https://source.android.com/docs/core/architecture/kernel/building-kernels)。
- Google GKI 文档：[Generic Kernel Image](https://source.android.com/docs/core/architecture/kernel/generic-kernel-image)。
