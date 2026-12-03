# modhide: 内核模块 + 用户态控制端
#
# 内核侧（必须有与目标设备完全一致、已配置且已运行过 modules_prepare 的
# 内核输出目录，GKI 设备用对应 android*-kernel 的 out 目录）：
#   make modules KDIR=/path/to/kernel/out
#
# 用户态（静态链接，直接 push 到设备）：
#   make tool TOOL_CC=aarch64-linux-gnu-gcc
#   make tool TOOL_CC=$ANDROID_NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang
#
# 静态自检（不接触设备）：
#   make check

KDIR ?=
ARCH ?= arm64
LLVM ?= 1
TOOL_CC ?= cc
PYTHON ?= python3

.PHONY: all modules tool check clean

all: check modules tool

modules:
	@test -n "$(KDIR)" || { echo "ERROR: set KDIR to a built kernel output directory" >&2; exit 2; }
	$(MAKE) -C "$(KDIR)" M="$(CURDIR)" ARCH="$(ARCH)" LLVM="$(LLVM)" modules

tool:
	$(TOOL_CC) -O2 -Wall -Wextra -static -o modhidectl modhidectl.c

check:
	$(PYTHON) verify_source.py .

clean:
	@test -n "$(KDIR)" || { echo "ERROR: set KDIR" >&2; exit 2; }
	$(MAKE) -C "$(KDIR)" M="$(CURDIR)" ARCH="$(ARCH)" LLVM="$(LLVM)" clean
	rm -f modhidectl
