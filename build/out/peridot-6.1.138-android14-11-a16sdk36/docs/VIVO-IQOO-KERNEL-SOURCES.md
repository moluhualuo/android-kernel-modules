# vivo / iQOO 官方手机内核源码目录

核对日期：2026-11-12。官方入口：[vivo Open Source](https://opensource.vivo.com/)；机型目录：[Project](https://opensource.vivo.com/Project)。

已读取官方 Mobile 目录全部 5 页，核对到 **125 个公开源码条目**；其中 64 个条目的名称或说明包含 iQOO。这是源码条目数量，多个 Android 版本可对应同一批机型。

vivo 通过网站提供源码包。下载地址由官方页面动态生成；下面保留稳定的官方入口、条目名和项目源码 ID，便于在页面定位。已向官方公开接口核对下列 8 个重点条目可生成源码地址，但没有打开下载地址，也没有下载源码包。

条目名中的 Android 版本不等于 Linux 内核版本；本次没有读取源码包内的 Makefile，因此不将这些条目标成已经确认的 5.15、6.1 或 6.6 内核。早期非 GKI 内核也保留在完整目录中。

## 重点平台和机型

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

在[官方 Project 页面](https://opensource.vivo.com/Project)的 Mobile 列表中，按上表的条目名定位，使用对应行的下载按钮获得源码地址。

## 全部 125 个公开手机源码条目

按官方页面返回顺序排列，保留原始条目名称和机型说明。平台和 Android 字段从条目名提取；旧条目未明确标注的字段保持为空缺说明。

| 官方条目名 | 平台（按条目名） | Android | 对应机型 / 官方说明 | 项目源码 ID |
| --- | --- | --- | --- | ---: |
| `android_15.0_kernel_UMS9230` | UMS9230 | 15.0 | JOVI Y19s,JOVI Y21,vivo Y04,vivo Y04e,vivo Y04s,vivo Y19e,vivo Y19s,vivo Y19s Pro,vivo Y21d,vivo Y21e | 174 |
| `android_16.0_kernel_MT6991T` | MT6991T | 16.0 | iQOO Z10 Turbo+,vivo X200T,vivo X200s | 173 |
| `android_16.0_kernel_MT6993` | MT6993 | 16.0 | vivo X Fold6,iQOO 15T,vivo X300,vivo X300 Pro,vivo X300 Pro 卫星通信版,vivo X300s,vivo X300s AI版 | 170 |
| `android_16.0_kernel_SM8850` | SM8850 | 16.0 | JOVI X300 Ultra,iQOO 15,iQOO 15 Ultra,vivo X300 Ultra,vivo X300 Ultra 卫星通信版 | 164 |
| `android_16.0_kernel_SM4450` | SM4450 | 16.0 | iQOO Z11i,vivo V30 Lite 5G,vivo V30 SE,vivo V40 Lite 5G,vivo V40 Lite/V40 Lite 5G,vivo V40 SE,vivo V40 SE 5G,vivo V40 SE 80W,vivo Y100 5G、vivo V30 Lite 5G,vivo Y200/V40 Lite/V40 Lite 5G,vivo Y200e 5G,vivo Y300 5G,vivo Y31 5G,vivo Y31e 5G,vivo Y31s 5G,vivo Y38 5G,vivo Y39 5G,vivo Y400 5G,vivo Y500+,vivo Y500i,vivo Y500i AI版,vivo Y58 5G,vivo Y60,vivo Y60 AI版,vivo Y60 Pro,vivo Y60m,vivo Y6t | 172 |
| `android_16.0_kernel_SM8845` | SM8845 | 16.0 | JOVI X300 FE,iQOO 15R,iQOO Z11 Turbo,vivo S50 Pro mini,vivo X300 E,vivo X300 FE | 171 |
| `android_16.0_kernel_SM6225-AF` | SM6225-AF | 16.0 | JOVI Y31,vivo T5,vivo Y31d | 169 |
| `android_16.0_kernel_UMS9360` | UMS9360 | 16.0 | vivo Y500,vivo Y500,vivo V70 Lite | 168 |
| `android_16.0_kernel_MT6881` | MT6881 | 16.0 | vivo S60 元气版 | 167 |
| `android_16.0_kernel_MT6769Z` | MT6769Z | 16.0 | vivo Y03,vivo Y18,vivo Y18e,vivo Y28 | 166 |
| `android_16.0_kernel_SM7635Pro` | SM7635PRO | 16.0 | iQOO Z11 5G,vivo T5 Pro 5G,vivo Y600 Turbo | 165 |
| `android_16.0_kernel_MT6858T` | MT6858T | 16.0 | vivo Y600 Pro,vivo Y600 Pro AI版 | 163 |
| `android_16.0_kernel_SM8475` | SM8475 | 16.0 | iQOO 10,iQOO 10 Pro,iQOO Neo7 Pro,iQOO Neo7 竞速版,iQOO Neo8,vivo X Flip,vivo X Fold+ | 162 |
| `android_16.0_kernel_MT6886` | MT6886 | 16.0 | iQOO Z9 5G,vivo S18e,vivo T3 5G | 161 |
| `android_16.0_kernel_MT6896` | MT6896 | 16.0 | iQOO Neo7 SE,vivo V30 Pro | 160 |
| `android_16.0_kernel_MT6983T` | MT6983T | 16.0 | iQOO Neo7 | 159 |
| `android_16.0_kernel_MT6899T` | MT6899T | 16.0 | iQOO Z11 | 158 |
| `android_16.0_kernel_SM6375` | SM6375 | 16.0 | Y200 Pro 5G,vivo V29e,vivo Y300 Plus 5G | 157 |
| `android_16.0_kernel_SM6450` | SM6450 | 16.0 | iQOO Z9x 5G,vivo V30e,vivo V40 Lite | 156 |
| `android_16.0_kernel_MT6985` | MT6985 | 16.0 | vivo X90,vivo X90 Pro,vivo X90s | 155 |
| `android_16.0_kernel_MT6899` | MT6899 | 16.0 | iQOO Z10 Turbo,vivo Y300 GT | 154 |
| `android_12.0_kernel_MT6768` | MT6768 | 12.0 | vivo V17 Neo | 153 |
| `android_16.0_kernel_MT6985T` | MT6985T | 16.0 | vivo V40 Pro,vivo T3 Ultra,vivo S18 Pro,vivo S19 Pro,iQOO Neo8 Pro | 152 |
| `android_16.0_kernel_SM7635` | SM7635 | 16.0 | iQOO Z10 5G,vivo T4 5G,vivo Y300 Pro+ | 151 |
| `android_15.0_kernel_SM7325Pro` | SM7325PRO | 15.0 | vivo S17 | 149 |
| `android_15.0_kernel_SM7325Pro+` | SM7325PRO+ | 15.0 | iQOO Z7,iQOO Z7 5G | 150 |
| `android_15.0_kernel_MT6877` | MT6877 | 15.0 | vivo Y100,vivo X80 Lite 5G,vivo V25 | 148 |
| `android_16.0_kernel_MT6989T` | MT6989T | 16.0 | iQOO Z9 Turbo+,vivo S20 Pro,vivo S30 Pro mini,vivo T4 Ultra,vivo X200 FE | 141 |
| `android_16.0_kernel_SM7550` | SM7550 | 16.0 | JOVI V50,iQOO Z9,iQOO Z9 5G,iQOO Z9s Pro 5G,vivo S18,vivo S19,vivo S20,vivo T3 Pro 5G,vivo V30,vivo V40,vivo V50 | 143 |
| `android_15.0_kernel_SM7635` | SM7635 | 15.0 | iQOO Z10 5G,vivo T4 5G,vivo Y300 Pro+ | 137 |
| `android_15.0_kernel_SM6225` | SM6225 | 15.0 | vivo Y27s,vivo Y36 | 136 |
| `android_16.0_kernel_MT6878` | MT6878 | 16.0 | JOVI V70 5G,V60 Lite 5G,V70 FE,Y500,Y51 Pro 5G,iQOO Z10R 5G,iQOO Z10x,iQOO Z10x 5G,vivo T4R 5G,vivo T4x 5G,vivo V40e,vivo V50e,vivo V60 Lite 5G,vivo V60e,vivo Y31 Pro 5G,vivo Y400 Pro 5G | 139 |
| `android_16.0_kernel_SM8550` | SM8550 | 16.0 | iQOO 11,iQOO 11 Pro,iQOO 11S,iQOO Neo9,iQOO Neo9 Pro,vivo X Fold2,vivo X Fold3,vivo X90 Pro+ | 144 |
| `android_16.0_kernel_SM6225Pro` | SM6225PRO | 16.0 | JOVI Y29,vivo V30 Lite,vivo V40 SE,vivo V50 Lite,vivo Y100,vivo Y29,vivo Y400 | 142 |
| `android_16.0_kernel_UMS9230` | UMS9230 | 16.0 | JOVI Y19s,JOVI Y21,Y11,vivo T5e,vivo Y04,vivo Y04e,vivo Y04s,vivo Y05,vivo Y05e,vivo Y11d,vivo Y11e,vivo Y19e,vivo Y19s,vivo Y19s Pro,vivo Y21d,vivo Y21e,vivo Y6c | 147 |
| `android_16.0_kernel_SM8635` | SM8635 | 16.0 | iQOO Neo 10R,iQOO Z9 Turbo,iQOO Z9 Turbo长续航版,vivo S50,vivo S60,vivo V70 Elite | 145 |
| `android_16.0_kernel_SM8735` | SM8735 | 16.0 | iQOO Neo 10,iQOO Z10 Turbo Pro | 146 |
| `android_16.0_kernel_MT6835T` | MT6835T | 16.0 | JOVI V50 Lite 5G,JOVI Y21 5G,JOVI Y29s 5G,Y21 5G,Y300c,iQOO Z10 Lite 5G,iQOO Z11 Lite 44W 5G,iQOO Z11 Lite 5G,iQOO Z9 Lite 5G,vivo T3 Lite 5G,vivo T4 Lite 5G,vivo T5 Lite 44W 5G,vivo T5 Lite 5G,vivo V50 Lite 5G,vivo Y11 5G,vivo Y19 5G,vivo Y19s 5G,vivo Y19sGT 5G,vivo Y21 5G,vivo Y28e 5G,vivo Y28s 5G,vivo Y29 5G,vivo Y29s 5G,vivo Y29t 5G,vivo Y300,vivo Y60e,vivo Y60e AI版,vivo Y60e m版,vivo Y60i,vivo Y60i AI版,vivo Y60i m版,vivo Y6t m版 | 138 |
| `android_16.0_kernel_MT6878T` | MT6878T | 16.0 | T5x 5G,Y51 Pro 5G,Y6m,iQOO Z11x,iQOO Z11x 5G,vivo T4R 5G,vivo T5x 5G,vivo Y500 Pro | 140 |
| `android_15.0_kernel_MT6985` | MT6985 | 15.0 | vivo X90 Pro,vivo X90,vivo X90s | 125 |
| `android_15.0_kernel_SM7750` | SM7750 | 15.0 | vivo S30,vivo T4 Pro,vivo V60 | 118 |
| `android_15.0_kernel_SM8550` | SM8550 | 15.0 | vivo X Fold3,vivo X Fold2,iQOO 11,iQOO Neo9,iQOO Neo9 Pro,iQOO 11 Pro,vivo X90 Pro+,iQOO 11S | 116 |
| `android_15.0_kernel_SM8650` | SM8650 | 15.0 | vivo X100 Ultra,vivo X Fold3 Pro,iQOO 12,iQOO 12 Pro | 115 |
| `android_16.0_kernel_MT6989` | MT6989 | 16.0 | vivo X100,vivo X100 Pro,iQOO Neo9 Pro | 113 |
| `android_15.0_kernel_MT6833` | MT6833 | 15.0 | vivo Y28 5G,vivo Y56 5G,vivo T2x 5G,vivo Y27 5G,vivo Y36 5G | 131 |
| `android_15.0_kernel_SM8475` | SM8475 | 15.0 | iQOO 10,iQOO Neo7 竞速版,iQOO 10 Pro,vivo X Flip,iQOO Neo8,vivo X Fold+,iQOO Neo7 Pro | 117 |
| `android_15.0_kernel_MT6886` | MT6886 | 15.0 | vivo T2 Pro 5G,iQOO Z9 5G,vivo T3 5G,iQOO Z7 Pro 5G,vivo S17e,vivo V27,vivo S18e | 130 |
| `android_15.0_kernel_MT6983T` | MT6983T | 15.0 | iQOO Neo7 | 126 |
| `android_14.0_kernel_MT6895T` | MT6895T | 14.0 | vivo S15 Pro | 135 |
| `android_15.0_kernel_SM4375` | SM4375 | 15.0 | vivo Y200 5G | 122 |
| `android_16.0_kernel_SM7750` | SM7750 | 16.0 | vivo S30,vivo T4 Pro,vivo V60,vivo V70 | 111 |
| `android_15.0_kernel_SM8735` | SM8735 | 15.0 | iQOO Z10 Turbo Pro,iQOO Neo10,iQOO Neo 10 | 114 |
| `android_15.0_kernel_SM7325` | SM7325 | 15.0 | vivo V29 | 119 |
| `android_15.0_kernel_SM6450` | SM6450 | 15.0 | vivo Y300 Pro,iQOO Z9x 5G,vivo V40 Lite,vivo V30e,vivo T3x 5G,vivo Y200 | 120 |
| `android_15.0_kernel_SM6375` | SM6375 | 15.0 | iQOO Z7x 5G,vivo Y100A,vivo V30 Lite,vivo V29 Lite 5G,vivo V29e 5G,vivo T2 5G,vivo Y300 Plus 5G,iQOO Z7s 5G,vivo Y78 5G,vivo V29e,vivo Y200 Pro 5G | 121 |
| `android_15.0_kernel_MT6789` | MT6789 | 15.0 | vivo V25e,vivo V27e,vivo T2 | 132 |
| `android_15.0_kernel_MT6893` | MT6893 | 15.0 | vivo S17t | 129 |
| `android_14.0_kernel_SM6375` | SM6375 | 14.0 | vivo Y78+ | 134 |
| `android_15.0_kernel_MT6989` | MT6989 | 15.0 | iQOO Neo9 Pro,vivo X100,vivo X100 Pro | 124 |
| `android_15.0_kernel_MT6899` | MT6899 | 15.0 | iQOO Z10 Turbo,vivo Y300 GT | 127 |
| `android_15.0_kernel_MT6769Z` | MT6769Z | 15.0 | vivo Y28,vivo Y17s,vivo Y27,vivo Y03,vivo Y18,vivo Y18e | 133 |
| `android_15.0_kernel_MT6991T` | MT6991T | 15.0 | iQOO Z10 Turbo+,vivo X200s | 123 |
| `android_15.0_kernel_MT6896` | MT6896 | 15.0 | iQOO Neo7 SE,vivo V30 Pro,vivo S16 Pro,iQOO Z8,vivo S17 Pro,vivo V29 Pro,iQOO Neo7,vivo V27 Pro | 128 |
| `android_15.0_kernel_SM6225Pro` | SM6225PRO | 15.0 | vivo Y400,vivo Y200,vivo V40 Lite,iQOO Z10 Lite,vivo Y29,vivo Y100,vivo V30 Lite,vivo V40 SE,vivo V50 Lite,JOVI Y29,vivo V60 Lite,vivo V70 Lite | 110 |
| `android_16.0_kernel_SM8750` | SM8750 | 16.0 | iQOO 13,vivo X200 Ultra,iQOO Neo10 Pro+,iQOO Neo11 | 108 |
| `android_16.0_kernel_MT6991` | MT6991 | 16.0 | vivo X200 Pro,vivo X200 Pro 卫星通信版,vivo X200,vivo X200 Pro mini,iQOO Neo10 Pro | 107 |
| `android_15.0_kernel_MT6878` | MT6878 | 15.0 | vivo Y300t,vivo Y300+,vivo T4x 5G,iQOO Z10x 5G,iQOO Z10x,vivo V50e,vivo T4R 5G,iQOO Z10R 5G,iQOO Z9s 5G,vivo Y31 Pro 5G,vivo Y400 Pro 5G,vivo V40e,vivo S19e,vivo Y500,vivo V60 Lite 5G,vivo V60e | 106 |
| `android_15.0_kernel_SM4450` | SM4450 | 15.0 | vivo Y400 5G,vivo Y300 Pro 5G,vivo V40 SE,vivo V40 SE 80W,vivo Y300 5G,vivo V40 Lite 5G,vivo Y200,vivo V40 Lite,vivo Y39 5G,vivo V30 SE,vivo Y200e 5G,vivo V40 SE 5G,vivo Y100 5G,vivo V30 Lite 5G,vivo Y300i,vivo Y31 5G,vivo Y31e 5G,vivo Y58 5G,vivo Y38 5G, | 105 |
| `android_14.0_kernel_SDM870` | SDM870 | 14.0 | vivo S16,iQOO Neo6 SE,iQOO Neo5 SE,vivo S15,iQOO Neo5,iQOO 7 | 104 |
| `android_15.0_kernel_MT6835T` | MT6835T | 15.0 | vivo Y29 5G,vivo Y50m 5G,vivo Y50 5G,vivo Y37t,vivo G3,vivo Y50i,vivo Y50c,vivo Y37,vivo T4 Lite 5G,iQOO Z10 Lite 5G,vivo V50 Lite 5G,vivo Y19 5G,vivo Y29s 5G,JOVI Y29s 5G,vivo Y19sGT 5G,vivo Y29t 5G,JOVI V50 Lite 5G,vivo Y19s 5G,vivo Y28s 5G,vivo T3 Lite 5G,iQOO Z9 Lite 5G,vivo Y28e 5G,vivo Y50e 5G | 103 |
| `android_15.0_kernel_MT6989T` | MT6989T | 15.0 | iQOO Z9 Turbo+,vivo S30 Pro mini,vivo T4 Ultra,vivo X200 FE,vivo X100s,iQOO Neo9S Pro,vivo X100s Pro,vivo S20 Pro | 102 |
| `android_16.0_kernel_SM8650` | SM8650 | 16.0 | vivo X Fold5,iQOO Neo9S Pro+,iQOO Neo10,vivo X Fold3 Pro,iQOO 12,vivo X100 Ultra,iQOO 12 Pro | 101 |
| `android_15.0_kernel_SM8450` | SM8450 | 15.0 | iQOO Neo6,iQOO 9 Pro,iQOO 9,vivo X80 Pro,vivo X Note,vivo X Fold | 100 |
| `android_14.0_kernel_mt6878` | MT6878 | 14.0 | iQOO Z9s 5G,V40e | 86 |
| `android_14.0_kernel_umS9230` | UMS9230 | 14.0 | Y03t,Y18i,Y18t,Y19s | 87 |
| `android_14.0_kernel_mt6835t` | MT6835T | 14.0 | Y28s 5G,T3 Lite 5G,iQOO Z9 Lite 5G,Y28e 5G,Y29 5G,Y300 | 88 |
| `android_14.0_kernel_sm6225Pro` | SM6225PRO | 14.0 | Y100,V30 Lite,Y200,V40 Lite | 89 |
| `android_14.0_kernel_sm4450` | SM4450 | 14.0 | Y200e 5G,V40 SE 5G,V30 SE,Y100 5G、V30 Lite 5G,Y58 5G,Y38 5G,V30e,Y300 5G,V40 Lite,V40 Lite 5G,Y200,Y200i | 90 |
| `android_15.0_kernel_mt6985t` | MT6985T | 15.0 | vivo V40 Pro,vivo S19 Pro,vivo S18 Pro,vivo T3 Ultra,iQOO Neo8 Pro | 91 |
| `android_15.0_kernel_sm7550` | SM7550 | 15.0 | vivo S18,iQOO Z9,vivo Y200 GT,iQOO Z9 5G,vivo V40,iQOO Z9s Pro 5G,vivo T3 Pro 5G,vivo S20,vivo V50,vivo V30,vivo S19,vivo Y200 Pro | 92 |
| `android_14.0_kernel_sm8650` | SM8650 | 14.0 | iQOO 12 Pro,X Fold3 Pro,X100 Ultra,iQOO Neo9S Pro+,iQOO Neo10,iQOO 12 | 93 |
| `android_14.0_kernel_mt6989` | MT6989 | 14.0 | X100,X100 Pro,iQOO Neo9 Pro | 94 |
| `android_14.0_kernel_mt6769z` | MT6769Z | 14.0 | Y12,Y33t,Y03,Y18e,Y18,Y28,Y36t,Y17s | 96 |
| `android_14.0_kernel_sm6450` | SM6450 | 14.0 | Y78t,Y100i,V30e,V40 Lite,Y200t,T3x 5G,iQOO Z9x 5G,Y200,Y300 Pro,iQOO Z9x,iQOO Z8x | 97 |
| `android_14.0_kernel_sm4375` | SM4375 | 14.0 | iQOO Z6 Lite 5G,vivo Y200 5G,Y200 5G | 95 |
| `android_13.0_kernel_mt6896` | MT6896 | 13.0 | iQOO Neo7,iQOO Neo7 SE,iQOO Z8,S16 Pro,S17 Pro,V27 pro,V27 Pro,V29 Pro,V30 Pro,Y100t | 85 |
| `android_13.0_kernel_mt6765` | MT6765 | 13.0 | Y01,Y01A,Y02,Y02A,Y02s,Y02t,Y11,Y12D,Y12s,Y15A,Y15C,Y15s,Y16,Y20,Y20i,Y21,Y3s | 84 |
| `android_13.0_kernel_mt6855` | MT6855 | 13.0 | Y78,Y78m,Y77t,Y77 | 83 |
| `android_13.0_kernel_mt6833` | MT6833 | 13.0 | Y27 5G,Y36 5G,Y35+,iQOO Z7i,Y56 5G,T2x 5G,V21e 5G,Y35,Y52 5G,Y72 5G,Y76 5G,Y55 5G,Y55s 5G,Y75 5G,Y77 5G,Y30 5G,iQOO U5e,Y33e,Y52t,T1 5G,Y77e,Y77e t1版,Y33s,Y33s NFC | 82 |
| `android_13.0_kernel_sm6375` | SM6375 | 13.0 | T2 5G,Y78+,iQOO Z7x,iQOO Z7x 5G,V29 Lite 5G,Y78 5G,iQOO Z7s 5G,Y100A,T1 5G,iQOO U5 | 81 |
| `android_13.0_kernel_sm8550` | SM8550 | 13.0 | iQOO 11S,X Fold2,iQOO 11 Pro,iQOO 11,X90 Pro+ | 80 |
| `android_13.0_kernel_sm8475` | SM8475 | 13.0 | X Flip,iQOO 10 Pro,iQOO 10,vivo X Fold+,iQOO 9T,iQOO Neo7,iQOO Neo8 | 79 |
| `android_13.0_kernel_sm6225` | SM6225 | 13.0 | Y36,Y33T,Y21T,iQOO Z6,T1,Y55,Y22s,Y35,Y21e | 78 |
| `android_13.0_kernel_mt6886` | MT6886 | 13.0 | V27,S17e | 77 |
| `android_13.0_kernel_mt6789` | MT6789 | 13.0 | V27e,V25e | 76 |
| `android_13.0_kernel_mt6985` | MT6985 | 13.0 | X90,X90 pro | 75 |
| `X80_Lite_5G` | 未从条目名确定 | 未标注 | X80_Lite_5G_kernel_oss.tar.gz was released on September 1, 2022 | 73 |
| `Y22s` | 未从条目名确定 | 未标注 | Y22s_kernel_oss.tar.gz was released on September 19, 2022 | 66 |
| `Y21` | 未从条目名确定 | 未标注 | Y21_kernel_oss.tar.gz  was released on August 27,2021 | 63 |
| `X80_Pro` | 未从条目名确定 | 未标注 | X80_Pro_kernel_oss.tar.gz was released on May 25, 2022 | 59 |
| `iQOO_Z6_5G` | 未从条目名确定 | 未标注 | iQOO_Z6_5G_kernel_oss.tar.gz was released on April 21, 2022 | 56 |
| `Y01` | 未从条目名确定 | 未标注 | Y01_kernel_oss.tar.gz was released on December 9, 2021 | 55 |
| `V23_5G` | 未从条目名确定 | 未标注 | V23_5G_kernel_oss.tar.gz was released on Mar 31,2022 | 54 |
| `Y76_5G` | 未从条目名确定 | 未标注 | Y76_5G_kernel_oss.tar.gz was released on Mar 24,2022 | 53 |
| `iQOO_Neo3` | 未从条目名确定 | 未标注 | iQOO_Neo3_kernel_oss.tar.gz was released on March 4,2022  | 52 |
| `T1_5G` | 未从条目名确定 | 未标注 | T1_5G_kernel_oss.tar.gz  was released on February 15,2022 | 51 |
| `iQOO_Z1` | 未从条目名确定 | 未标注 | iQOO_Z1_kernel_oss.tar.gz  was released on February 8,2022 | 48 |
| `Y21L` | 未从条目名确定 | 未标注 | Y21L_kernel_oss.tar.gz was released on  Jan 28,2022 | 47 |
| `Y11` | 未从条目名确定 | 未标注 | Y11_kernel_oss.tar.gz was released on Jan 24,2022 | 46 |
| `Y51` | 未从条目名确定 | 未标注 | Y51_kernel_oss.tar.gz was released on January 6,2022 | 45 |
| `X21` | 未从条目名确定 | 未标注 | X21_kernel_oss.tar.gz was released on December 30,2021 | 29 |
| `Y81` | 未从条目名确定 | 未标注 | Y81_kernel_oss.tar.gz was released on December 29,2021 | 28 |
| `Y33` | 未从条目名确定 | 未标注 | Y33_kernel_oss.tar.gz was released on September 26,2021 | 27 |
| `Y53s` | 未从条目名确定 | 未标注 | Y53s_kernel_oss.tar.gz was released on September 26,2021 | 23 |
| `Y33s` | 未从条目名确定 | 未标注 | Y33s_kernel_oss.tar.gz was released on October 1,2021 | 24 |
| `Y21s` | 未从条目名确定 | 未标注 | Y21s_kernel_oss.tar.gz was released on October 1,2021 | 26 |
| `Y11s` | 未从条目名确定 | 未标注 | Y11s_kernel_oss.tar.gz was released on September 30,2020 | 20 |
| `Y3s` | 未从条目名确定 | 未标注 | Y3s_kernel_oss.tar.gz was released on July 15,2021 | 15 |
| `X60_Pro` | 未从条目名确定 | 未标注 | X60_Pro_kernel_oss.tar.gz was released on June 5,2021 | 71 |
| `V21_5G` | 未从条目名确定 | 未标注 | V21_5G_kernel_oss.tar.gz was released on june 16,2021 | 13 |
| `V21e` | 未从条目名确定 | 未标注 | V21e_kernel_oss.tar.gz was released on April 14,2021 | 12 |
| `Y72_5G` | 未从条目名确定 | 未标注 | Y72_5G_kernel_oss.tar.gz was released on March 23,2021 | 11 |
| `Y70` | 未从条目名确定 | 未标注 | Y70_kernel_oss.tar.gz was released on September 15,2020 | 7 |
| `Y20s` | 未从条目名确定 | 未标注 | Y20s_kernel_oss.tar.gz was released on September 17,2020 | 8 |
| `X51_5G` | 未从条目名确定 | 未标注 | X51_5G_kernel_oss.tar.gz was released on July 31,2020 | 10 |

## 官方元数据来源

- 页面：[vivo Open Source / Project](https://opensource.vivo.com/Project)。
- 列表来自官方网页使用的公开 `getProjectPage` 查询接口，Mobile 分类，分页大小 30。
- 重点条目的地址通过官方网页使用的公开 `getPubSourceDownloadUrl` 查询接口核对。
