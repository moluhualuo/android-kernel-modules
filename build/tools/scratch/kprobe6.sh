#!/bin/bash
T=/root/kbuild/gki-6.1.138
OUT=/mnt/d/xianmu/nh/android-kernel/build/.kmod-report6.txt
{
echo "=== unprotected header ==="
grep -n "NR_UNPROTECTED_SYMBOLS\|MAX_UNPROTECTED_NAME_LEN" $T/include/generated/gki_module_unprotected.h | head
sed -n '1,20p' $T/include/generated/gki_module_unprotected.h
echo
echo "our syms present in unprotected list:"
for s in __arch_copy_from_user __arch_copy_to_user __check_object_size __kmalloc __list_add_valid __list_del_entry_valid __mutex_init __put_task_struct __stack_chk_fail _printk alt_cb_patch_nops capable cpu_hwcaps find_get_pid get_pid_task gic_nonsecure_priorities kfree kmalloc_caches kmalloc_trace kobject_add kobject_del memcpy memset misc_deregister misc_register mmput mutex_lock mutex_lock_interruptible mutex_unlock param_ops_bool param_ops_charp put_pid refcount_warn_saturate register_kprobe strcmp unregister_kprobe fortify_panic strncmp strnlen strscpy; do
  if grep -q "\"$s\"" $T/include/generated/gki_module_unprotected.h; then echo "UNPROTECTED: $s"; fi
done
echo "=== end ==="
} > $OUT 2>&1
echo done