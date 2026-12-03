#!/bin/bash
T=/root/kbuild/gki-6.1.138
OUT=/mnt/d/xianmu/nh/android-kernel/build/.kmod-report4.txt
{
echo "=== same_magic anywhere ==="
grep -rn "same_magic" $T/kernel $T/include 2>/dev/null | grep -v "\.o\.cmd" | head
echo
echo "=== vermagic.h ==="
cat $T/include/linux/vermagic.h 2>/dev/null
echo
echo "=== gki_is_module_protected_export callers ==="
grep -rn "gki_is_module_protected_export\|gki_is_module_unprotected_symbol" $T/kernel $T/arch 2>/dev/null | grep -v "\.o\.cmd"
echo
echo "=== protected list head/tail ==="
sed -n '8,30p' $T/include/generated/gki_module_protected_exports.h
echo "..."
tail -5 $T/include/generated/gki_module_protected_exports.h
echo
echo "=== our symbols in protected list? ==="
for s in __arch_copy_from_user __arch_copy_to_user __check_object_size __kmalloc __list_add_valid __list_del_entry_valid __mutex_init __put_task_struct __stack_chk_fail _printk alt_cb_patch_nops capable cpu_hwcaps find_get_pid get_pid_task gic_nonsecure_priorities kfree kmalloc_caches kmalloc_trace kobject_add kobject_del memcpy memset misc_deregister misc_register mmput mutex_lock mutex_lock_interruptible mutex_unlock param_ops_bool param_ops_charp put_pid refcount_warn_saturate register_kprobe strcmp unregister_kprobe fortify_panic strncmp strnlen strscpy; do
  if grep -q "\"$s\"" $T/include/generated/gki_module_protected_exports.h; then echo "PROTECTED: $s"; fi
done
echo "=== end ==="
} > $OUT 2>&1
echo done