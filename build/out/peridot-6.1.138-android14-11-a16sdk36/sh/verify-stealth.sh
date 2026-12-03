#!/system/bin/sh
# 一次性验证：app 视角可达性 + 清理 /data/local/tmp
# devname 从 /data/adb/mstd/devname 读取；传位置参数可覆盖
T=/data/adb/mstd/tools
STATE=/data/adb/mstd/devname
NAME=z8k2vq
if [ $# -ge 1 ] && [ -n "$1" ]; then
	NAME=$1
elif [ -s "$STATE" ]; then
	NAME=$(tr -d ' \r\n' < "$STATE")
fi
echo "devname=$NAME"

echo "===== 0. 清理 /data/local/tmp ====="
rm -f /data/local/tmp/statprobe /data/local/tmp/dirp
echo "tmp entries: $(ls -A /data/local/tmp 2>/dev/null | wc -l)"

echo ""
echo "===== 1. root 视角：模块活着，真名可用 ====="
echo "dev:        $(ls -l /dev/$NAME 2>/dev/null || echo MISSING)"
echo "sys_class:  $(ls -d /sys/class/misc/$NAME 2>/dev/null || echo MISSING)"
echo "proc_misc:  $(grep -w $NAME /proc/misc 2>/dev/null || echo MISSING)"
echo "proc_modules mstd: $(grep -cw mstd /proc/modules 2>/dev/null)  $NAME: $(grep -cw $NAME /proc/modules 2>/dev/null)"
echo "sys_module: $(ls -d /sys/module/$NAME 2>/dev/null || echo 'absent(hidden)')"
echo "kallsyms:   $(grep -c "\[$NAME\]" /proc/kallsyms)"
echo "taint:      $(cat /proc/sys/kernel/tainted)"

echo ""
echo "===== 2. app 视角：全路径探针 ====="
"$T/statprobe" --uid 10123 --con u:r:untrusted_app:s0

echo ""
echo "===== 3. app 视角：目录枚举 ====="
"$T/dirp" --uid 10123 --con u:r:untrusted_app:s0 2>/dev/null || echo "(dirp not deployed)"

echo ""
echo "===== 4. dmesg ====="
echo "oops_count=$(dmesg | grep -icE 'oops|panic|BUG:|Call trace')"

echo ""
echo "===== 5. 收尾：tmp 清空 ====="
rm -f /data/local/tmp/statprobe /data/local/tmp/dirp /data/local/tmp/v.sh
echo "tmp entries: $(ls -A /data/local/tmp 2>/dev/null | wc -l)"
