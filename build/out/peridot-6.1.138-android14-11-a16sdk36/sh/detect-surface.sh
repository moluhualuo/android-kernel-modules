#!/system/bin/sh
# detect-surface.sh — 枚举 mstd 在设备上的全部可检测痕迹
#
# 用法（设备侧）：
#   sh detect-surface.sh
#
# 不修改任何东西，只读。逐项打印 "可见/隐藏"，最后给结论。
# 每一项都对应一个真实的反作弊/取证检查点，右侧注释说明谁能看到它。

M=${1:-mstd}
HIT=0
MISS=0

ok()  { echo "  [可见] $*"; HIT=$((HIT+1)); }
no()  { echo "  [隐藏] $*"; MISS=$((MISS+1)); }
hdr() { echo; echo "== $* =="; }

echo "目标模块名: $M"
echo "内核: $(uname -r)"

hdr "1. /proc/modules（lsmod 的数据源）"
if grep -q "^$M " /proc/modules 2>/dev/null; then
    ok "/proc/modules 里有 $M —— 任何 app 都能 lsmod 看到"
    grep "^$M " /proc/modules
else
    no "/proc/modules 无 $M"
fi

hdr "2. /sys/module/$M"
if [ -e "/sys/module/$M" ]; then
    ok "/sys/module/$M 存在 —— 任何 app 都能 stat 到"
    ls -d "/sys/module/$M"/* 2>/dev/null
else
    no "/sys/module/$M 不存在"
fi

hdr "3. /proc/misc（misc 设备表，misc_register 就会进）"
if grep -qw "$M" /proc/misc 2>/dev/null; then
    ok "/proc/misc 里有 $M —— **hide 不会摘它，必须 detach**"
    grep -w "$M" /proc/misc
else
    no "/proc/misc 无 $M"
fi

hdr "4. /sys/class/misc/$M 与 /sys/devices/virtual/misc/$M"
if [ -e "/sys/class/misc/$M" ]; then
    ok "/sys/class/misc/$M 存在 —— device_create 建的，只有 misc_deregister 会删"
else
    no "/sys/class/misc/$M 不存在"
fi
if [ -e "/sys/devices/virtual/misc/$M" ]; then
    ok "/sys/devices/virtual/misc/$M 存在"
    for f in dev uevent; do
        [ -r "/sys/devices/virtual/misc/$M/$f" ] && \
            echo "        $f: $(cat /sys/devices/virtual/misc/$M/$f 2>/dev/null | tr '\n' ' ')"
    done
else
    no "/sys/devices/virtual/misc/$M 不存在"
fi

hdr "5. /dev 节点"
if [ -e "/dev/$M" ]; then
    ok "/dev/$M 存在 —— ls /dev 就能看到"
    ls -l "/dev/$M"
else
    no "/dev/$M 不存在"
fi

hdr "6. /proc/kallsyms 里的模块符号"
N=$(grep -c "\[$M\]" /proc/kallsyms 2>/dev/null)
if [ "${N:-0}" -gt 0 ]; then
    ok "/proc/kallsyms 有 $N 条 [$M] 符号"
    grep "\[$M\]" /proc/kallsyms | head -3
else
    no "/proc/kallsyms 无 [$M] 符号（module_list unlink 后遍历不到）"
fi

hdr "7. /sys/kernel/tracing 或 debugfs 的 kprobe 残留"
for d in /sys/kernel/tracing/kprobe_events /sys/kernel/debug/kprobes/list /sys/kernel/tracing/kprobes; do
    [ -r "$d" ] && echo "  $d: $(wc -l < "$d" 2>/dev/null) 行" && head -3 "$d" 2>/dev/null
done
echo "  （mstd 用 register_kprobe 抓 kallsyms_lookup_name，注册完即 unregister）"

hdr "8. 内核 taint 位"
T=$(cat /proc/sys/kernel/tainted 2>/dev/null)
echo "  tainted=$T"
if [ -n "$T" ]; then
    [ $(( T & 4096 )) -ne 0 ] && ok "bit12 OOT_MODULE(O) 置位 —— 加载了树外模块" || no "bit12 未置位"
    [ $(( T & 8192 )) -ne 0 ] && ok "bit13 UNSIGNED_MODULE(E) 置位" || no "bit13 未置位（未签名模块被强制加载才会置）"
fi

hdr "9. dmesg 里的模块字样"
N=$(dmesg 2>/dev/null | grep -ci "$M")
if [ "${N:-0}" -gt 0 ]; then
    ok "dmesg 有 $N 行提到 $M"
    dmesg 2>/dev/null | grep -i "$M" | tail -3
else
    no "dmesg 无 $M 字样"
fi

hdr "10. /proc/devices（只显示主号，一般不泄露）"
grep -w misc /proc/devices 2>/dev/null | sed 's/^/  /'

hdr "11. module_list 与实际 struct module 的落差（需内核驱动才查得到）"
NR_MOD=$(grep -c '^[a-z_0-9]* ' /proc/modules 2>/dev/null)
NR_SYS=$(ls -d /sys/module/*/ 2>/dev/null | wc -l)
echo "  /proc/modules 条数 : $NR_MOD"
echo "  /sys/module 子目录 : $NR_SYS"
echo "  两者不一致说明有模块从枚举里消失（但这对内核反作弊是已知手法）"

hdr "12. 全局 page fault 计数（读取动作的痕迹）"
if [ -r /proc/vmstat ]; then
    echo "  pgfault = $(grep '^pgfault ' /proc/vmstat | awk '{print $2}')"
    echo "  注：读目标内存会让全局 pgfault 增长，但目标自己的 min_flt 不变"
    echo "      （mm_account_fault 里 current->min_flt++ ，记在调用者头上）"
fi
if [ -r /proc/self/stat ]; then
    echo "  本进程 min_flt = $(awk '{print $10}' /proc/self/stat)"
fi

echo
echo "================ 小结 ================"
echo "可见项: $HIT   隐藏项: $MISS"
if [ "$HIT" -gt 0 ]; then
    echo
    echo "要全部消掉（除第 11/12 项外）："
    echo "  1) 加载时带 hide_on_load=1 scrub_on_hide=1 detach_on_bind=1"
    echo "     注意 detach_on_bind 要等第一次 BIND 成功后才摘设备，"
    echo "     在此之前 /dev /proc/misc /sys/class/misc 仍然暴露。"
    echo "  2) 或者加载后立刻执行："
    echo "     appmemctl hide --scrub     # 摘 module_list + 清 name"
    echo "     appmemctl detach           # 摘 misc 设备（/dev 节点由 ueventd 删）"
    echo "  3) dmesg 里的字样来自 pr_info，清不掉，只能重启后重新加载时少打日志。"
fi
