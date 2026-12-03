#!/system/bin/sh
# 安全版 mstd 上线：不带任何 kprobe/hide_paths，只用模块自身的 detach 机制
KO=/data/adb/mstd/mstd.ko
CTL=/data/local/tmp/appmemctl

echo "===== 1. 加载前基线 ====="
echo "modules=$(grep -c . /proc/modules)"
echo "taint=$(cat /proc/sys/kernel/tainted)"
echo "proc_misc_mstd=$(grep -cw mstd /proc/misc || true)"
echo "sys_class_misc_mstd=$(ls -d /sys/class/misc/mstd 2>/dev/null | wc -l)"
echo "dev_mstd=$(ls -l /dev/mstd 2>/dev/null | wc -l)"

echo ""
echo "===== 2. insmod (hide_on_load=1 scrub_on_hide=1 detach_on_bind=1) ====="
insmod "$KO" hide_on_load=1 scrub_on_hide=1 detach_on_bind=1
echo "insmod rc=$?"
sleep 1

echo ""
echo "===== 3. 加载后 / detach 前 ====="
echo "modules=$(grep -c . /proc/modules)"
echo "taint=$(cat /proc/sys/kernel/tainted)"
echo "proc_misc: $(grep -w mstd /proc/misc || echo '(none)')"
echo "sys_class: $(ls -d /sys/class/misc/mstd 2>/dev/null || echo '(none)')"
echo "dev_node : $(ls -l /dev/mstd 2>/dev/null || echo '(none)')"

echo ""
echo "===== 4. 触发首次 BIND -> 自动 detach ====="
P=$(pidof surfaceflinger)
echo "target pid=$P"
"$CTL" "$P" read 0x0 16 2>&1 | head -2
echo "read rc=$?"
sleep 1

echo ""
echo "===== 5. detach 后：四个暴露面 ====="
echo "proc_misc: $(grep -w mstd /proc/misc || echo '(none)')"
echo "sys_class: $(ls -d /sys/class/misc/mstd 2>/dev/null || echo '(none)')"
echo "sys_dev  : $(ls -d /sys/devices/virtual/misc/mstd 2>/dev/null || echo '(none)')"
echo "dev_node : $(ls -l /dev/mstd 2>/dev/null || echo '(none)')"
echo "modules  : $(grep -cw mstd /proc/modules || echo 0)"
echo "kallsyms : $(grep -c '\[mstd\]' /proc/kallsyms)"
echo "taint    : $(cat /proc/sys/kernel/tainted)"

echo ""
echo "===== 6. dmesg ====="
dmesg | tail -25
echo ""
echo "oops_count=$(dmesg | grep -icE 'oops|panic|BUG:|Call trace')"
