#!/system/bin/sh
# load-stealth.sh — 长期可用 + app 不可见 的加载方式（devname 随机化版）
#
# 设计依据（全部为真机实测）：
#   1. app 域 opendir("/sys/class/misc") = EACCES   -> 无法枚举，只能按名字 stat
#   2. app 域 opendir("/dev")           = EACCES   -> 同上
#   3. app 域 open("/proc/misc")        = EACCES   -> 同上
#   4. app 域 stat("/proc/sys/kernel/tainted") = EACCES
#   5. hide_on_load=1 摘掉 module_list + kobject_del -> /proc/modules、/sys/module/<n>、
#      /proc/kallsyms 的 [<n>] 全部消失
#   => 唯一残留的抓手是「知道设备名去 stat /sys/class/misc/<name>」。
#      因此只要 devname 不可猜，就没有可达路径。
#
# 与 detach_on_bind=1 的区别：
#   detach 让设备彻底消失（连 /dev 节点都没了），但模块随之变成一次性
#   —— 之后任何进程都 open 不到，数据面作废，只能重启清理。
#   这里保留设备，长期可用，靠「名字不可猜」达成同样的不可见性。
#
# devname 来源优先级（本脚本的改动点）：
#   1. 位置参数 $1           -> sh load-stealth.sh <name>   显式指定
#   2. /data/adb/mstd/devname -> 上次生成的，root-only 0600，chcon adb_data_file
#   3. 新生成                 -> /proc/sys/kernel/random/uuid 去横线取 8 位 hex；
#                                无该文件时退回两次 $RANDOM（mksh 算术是 32 位，
#                                这里只用 printf %x，不碰 $(())）
#   生成/显式指定的名字立即落盘，保证 appmemctl / verify-stealth / soak-stealth
#   三处永远取到同一个名字。名字丢失且模块在跑 -> 无法枚举回来，只能重启。

set -u
KO=/data/adb/mstd/mstd.ko
CTL=/data/adb/mstd/tools/appmemctl
STATE=/data/adb/mstd/devname

gen_name() {
	# tr 的 SET 里 '-' 放末尾才是字面量（放开头会被当范围/选项，GNU tr 直接报错）
	if [ -r /proc/sys/kernel/random/uuid ]; then
		tr -d '\r\n-' < /proc/sys/kernel/random/uuid | cut -c1-8
	else
		printf 'k%04x%04x' "$RANDOM" "$RANDOM"
	fi
}

if [ $# -ge 1 ] && [ -n "$1" ]; then
	NAME=$1
	SRC=argv
elif [ -s "$STATE" ]; then
	NAME=$(tr -d ' \r\n' < "$STATE")
	SRC=state
else
	NAME=$(gen_name)
	SRC=generated
fi

# 合法性：6..16 位 [a-z0-9_]，且不得含 mstd / modhide 子串（否则等于自曝）
case "$NAME" in
	''|*[!a-z0-9_]*)
		echo "bad devname '$NAME': only [a-z0-9_] allowed"
		exit 2 ;;
esac
if [ ${#NAME} -lt 6 ] || [ ${#NAME} -gt 16 ]; then
	echo "bad devname '$NAME': length must be 6..16"
	exit 2
fi
case "$NAME" in
	*mstd*|*modhide*)
		echo "bad devname '$NAME': must not contain mstd/modhide"
		exit 2 ;;
esac

if [ "$SRC" != state ]; then
	if printf '%s\n' "$NAME" > "$STATE" 2>/dev/null; then
		chmod 600 "$STATE" 2>/dev/null
		chown root:root "$STATE" 2>/dev/null
		chcon u:object_r:adb_data_file:s0 "$STATE" 2>/dev/null \
			|| echo "warn: chcon failed on $STATE (label may be shell_data_file)"
	else
		echo "warn: cannot write $STATE (next run will generate a different name)"
	fi
fi

echo "===== 1. 加载前 ====="
echo "devname=$NAME (source=$SRC)"
echo "modules=$(grep -c . /proc/modules) taint=$(cat /proc/sys/kernel/tainted)"
echo "guess_check: $(ls -d /sys/class/misc/mstd 2>/dev/null || echo 'mstd absent (good)')"

echo ""
if [ -e "/dev/$NAME" ]; then
	echo "===== 2. /dev/$NAME 已存在，跳过 insmod（模块在跑）====="
	INSMOD_RC=0
else
	echo "===== 2. insmod hide_on_load=1 scrub_on_hide=1 devname=$NAME ====="
	insmod "$KO" hide_on_load=1 scrub_on_hide=1 devname="$NAME"
	INSMOD_RC=$?
	echo "insmod rc=$INSMOD_RC"
	sleep 1
fi

echo ""
echo "===== 3. root 视角：模块是否活着 ====="
echo "dev_node : $(ls -l /dev/$NAME 2>/dev/null || echo MISSING)"
echo "sys_class: $(ls -d /sys/class/misc/$NAME 2>/dev/null || echo MISSING)"
echo "proc_misc: $(grep -w $NAME /proc/misc 2>/dev/null || echo MISSING)"
echo "modules  : $(grep -cw $NAME /proc/modules 2>/dev/null)"
echo "sysmod   : $(ls -d /sys/module/$NAME 2>/dev/null || echo 'absent (hidden)')"
echo "kallsyms : $(grep -c "\[$NAME\]" /proc/kallsyms)"
echo "taint    : $(cat /proc/sys/kernel/tainted)"

if [ ! -e "/dev/$NAME" ]; then
	echo ""
	echo "!! /dev/$NAME 不存在：若 insmod rc=0，说明模块可能已用别的名字加载"
	echo "!! state 丢失时 root 侧仍可从 /proc/misc 反查（app 域列不出，root 可以）："
	echo "!!   cat /proc/misc | awk 'NR>1 && length(\$2)>=6 && length(\$2)<=16 && \$2 ~ /^[a-z0-9_]+\$/ {print \$2}' \\"
	echo "!!     | grep -vxE 'binder|hwbinder|vndbinder|ashmem|binderfs|fuse|uhid|rfkill'"
	echo "!! 查到后：sh load-stealth.sh <name> 复用该名字。"
	exit 3
fi

echo ""
echo "===== 4. 数据面自检 ====="
"$CTL" -d /dev/$NAME selftest 2>&1 | tail -5
echo ""
echo "--- 读 system_server 堆 ---"
P=$(pidof system_server)
echo "pid=$P"
"$CTL" -d /dev/$NAME "$P" read 0x02000000 32

echo ""
echo "===== 5. dmesg ====="
echo "oops_count=$(dmesg | grep -icE 'oops|panic|BUG:|Call trace')"
dmesg | tail -6

echo ""
echo "下一步：sh /data/adb/mstd/tools/verify-stealth.sh   （读 $STATE，无需再传名字）"
