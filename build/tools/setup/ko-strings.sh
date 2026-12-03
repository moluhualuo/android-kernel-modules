cd /mnt/d/xianmu/nh/android-kernel/build/out/peridot-6.1.138-android14-11-a16sdk36/module || exit 1
KO=mstd-6.1.138-android14-11-a16sdk36.ko
echo '=== 字符串里与「运行期解析 / 隐藏 / ioctl」相关的 ==='
strings -a "$KO" | grep -iE 'access_process|kallsyms|kprobe|module_list|kobject|name\[|scrub|detach|%s' | sort -u | head -40
echo
echo '=== CLI 侧 ioctl 号（appmemctl 反查 mstd 的 _IO 定义）==='
A=../bin/appmemctl-6.1.138-android14-11-a16sdk36
strings -a "$A" | grep -iE 'appmem|bind|read|write|hide|detach|status|magic' | head -30
echo
echo '=== 模块大小 / 依赖 ==='
ls -l "$KO" | awk '{print $5, $9}'
