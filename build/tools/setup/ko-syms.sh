cd /mnt/d/xianmu/nh/android-kernel/build/out/peridot-6.1.138-android14-11-a16sdk36/module || exit 1
KO=mstd-6.1.138-android14-11-a16sdk36.ko
echo '=== 节头（symtab 相关） ==='
readelf -S -W "$KO" | grep -E 'symtab|strtab|versions|this_module'
echo
echo '=== undefined 符号（SHN_UNDEF）==='
readelf -s -W "$KO" | awk '$7=="UND" && $8!="" {print $8}' | sed 's/@.*//' | sort -u
echo
echo '=== 导出的全局符号 ==='
readelf -s -W "$KO" | awk '$5=="GLOBAL" && $7!="UND" {print $8}' | sort -u | head -60
