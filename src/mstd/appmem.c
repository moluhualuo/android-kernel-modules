// SPDX-License-Identifier: GPL-2.0
/*
 * appmem — Ptrace-policy checked application data memory interface.
 * stealth build (loads as module "mstd").
 *
 * v2: self-hiding integrated (mechanics ported from modhide v2):
 *   - hide_on_load=1       init self-hides: unlink from `modules` +
 *                          kobject_del, optional name scrub, all under
 *                          module_mutex (load_module already holds it).
 *   - scrub_on_hide=1      zero struct module name[] on hide; restored on show.
 *   - detach_on_bind=1     first successful APPMEM_BIND detaches the misc
 *                          device (/proc/misc + /sys/class/misc + node);
 *                          already-open fds keep working (.owner/.fops bound
 *                          at open). One-shot: never re-registered.
 *   - APPMEM_HIDE/DETACH/STATUS ioctls for on-demand control.
 *
 * Lock order (checked): module_mutex -> am_stealth_mutex.
 *   init/exit run under load_module/delete_module which hold module_mutex
 *   already (have_module_mutex=true variants; re-locking would self-deadlock).
 *   ioctl paths take module_mutex themselves (have_module_mutex=false).
 *   am_stealth_mutex is never taken before module_mutex anywhere.
 *
 * Failure safety:
 *   hide fails only in probe (list neighbor / kobject kset checks) before any
 *   mutation; show tolerates -EEXIST on kobject_add and keeps hidden=true
 *   until the relink succeeds, so a half-restored state converges on retry.
 *   exit restores visibility first, then deregisters the device only if it
 *   was never detached (double misc_deregister = misc_list UAF).
 */
#include <linux/capability.h>
#include <linux/compat.h>
#include <linux/err.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/kobject.h>
#include <linux/kprobes.h>
#include <linux/kernel.h>
#include <linux/miscdevice.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/pid.h>
#include <linux/ptrace.h>
#include <linux/sched/mm.h>
#include <linux/sched/task.h>
#include <linux/slab.h>
#include <linux/string.h>
#include <linux/uaccess.h>
#include "appmem.h"

struct appmem_context {
    struct mutex lock;
    struct pid *pid;
};

/* Forward decl: stealth paths below detach this device. */
static struct miscdevice appmem_device;

/* ---------------- stealth state ---------------- */

static bool am_hidden;
static bool am_dev_detached;
static bool am_name_scrubbed;
static unsigned int am_list_offset;
static unsigned int am_kobj_offset;
static struct list_head *am_saved_prev;
static struct list_head *am_saved_next;
static struct kobject *am_saved_parent;
static char am_saved_name[MODULE_NAME_LEN];

/* Serializes one-shot checks (dev_detached) and state transitions. */
static DEFINE_MUTEX(am_stealth_mutex);

static bool am_hide_on_load;
static bool am_scrub_on_hide;
static bool am_detach_on_bind;
static char *am_devname = "mstd";
module_param_named(hide_on_load, am_hide_on_load, bool, 0);
module_param_named(scrub_on_hide, am_scrub_on_hide, bool, 0);
module_param_named(detach_on_bind, am_detach_on_bind, bool, 0);
module_param_named(devname, am_devname, charp, 0);
MODULE_PARM_DESC(hide_on_load, "unlink self from module enumeration right after init");
MODULE_PARM_DESC(scrub_on_hide, "zero struct module name[] when hiding");
MODULE_PARM_DESC(detach_on_bind, "detach misc device after first successful BIND");
MODULE_PARM_DESC(devname, "misc device name (default mstd)");

/* Kernel-space pointer sanity per architecture (probe aid, not a boundary). */
static bool am_is_kernel_ptr(unsigned long v)
{
#if defined(CONFIG_ARM64)
	return (v >> 48) == 0xffffUL;
#elif defined(CONFIG_X86_64)
	return (v >> 47) == 0x1ffffUL;
#elif defined(CONFIG_RISCV) && defined(CONFIG_64BIT)
	return (v >> 34) == 0x3ffffff0UL;
#else
	return (v >> 30) == 0x3UL;
#endif
}

static int am_probe_list(struct module *mod)
{
	struct list_head *node = &mod->list;

	am_list_offset = (unsigned int)((char *)node - (char *)mod);
	if (!am_is_kernel_ptr((unsigned long)node->prev) ||
	    !am_is_kernel_ptr((unsigned long)node->next))
		return -ENOENT;
	/* Mutual links prove this is really the live `modules` list node. */
	if (node->prev->next != node || node->next->prev != node)
		return -ENOENT;
	return 0;
}

static int am_probe_kobj(struct module *mod)
{
	struct kobject *kobj = &mod->mkobj.kobj;

	am_kobj_offset = (unsigned int)((char *)kobj - (char *)mod);
	/* 6.1: struct kset 没有 name 成员，名字挂在 kset->kobj.name 上。 */
	if (!kobj->kset || !kobj->kset->kobj.name)
		return -ENOENT;
	if (strcmp(kobj->kset->kobj.name, "module"))
		return -ENOENT;
	return 0;
}

/*
 * GKI 不导出三个必需符号，全部运行期解析：
 *   module_mutex      —— kernel/module/main.c 的 DEFINE_MUTEX，无 EXPORT_SYMBOL
 *   mm_access         —— kernel/fork.c，无 EXPORT_SYMBOL（GKI KMI 也不含）
 *   access_remote_vm  —— mm/memory.c，无 EXPORT_SYMBOL
 * 直接引用会在 modpost 阶段报 undefined（实测：ERROR: modpost: "mm_access"
 * [/root/build/appmem/mstd.ko] undefined!）。解析路径：
 *   register_kprobe("kallsyms_lookup_name") 取地址 → 查符号名。
 * 需要 CONFIG_KALLSYMS_ALL=y（GKI 5.10/6.1 默认开启）。
 *
 * 解析失败时的行为分两组：module_mutex 缺失 ⇒ 拒绝隐藏（不无锁改链表，
 * 也不把自己锁死）；数据面两个符号缺失 ⇒ bind/read/write 返回 -ENOENT。
 */
static struct mutex *am_mod_mutex;
static struct mm_struct *(*am_mm_access)(struct task_struct *task,
					 unsigned int mode);
static int (*am_access_remote_vm)(struct mm_struct *mm, unsigned long addr,
				  void *buf, int len, unsigned int gup_flags);

static int am_resolve_symbols(void)
{
	struct kprobe kp;
	unsigned long (*lookup)(const char *name) = NULL;

	memset(&kp, 0, sizeof(kp));
	kp.symbol_name = "kallsyms_lookup_name";
	if (register_kprobe(&kp))
		return -ENOENT;
	lookup = (unsigned long (*)(const char *))kp.addr;
	unregister_kprobe(&kp);
	if (!lookup)
		return -ENOENT;

	am_mod_mutex = (struct mutex *)lookup("module_mutex");
	am_mm_access = (void *)lookup("mm_access");
	am_access_remote_vm = (void *)lookup("access_remote_vm");

	if (!am_mod_mutex || !am_mm_access || !am_access_remote_vm)
		return -ENOENT;
	return 0;
}

/*
 * Core hide. have_module_mutex: init runs under load_module which already
 * holds module_mutex — callers there pass true and this function must NOT
 * re-lock. ioctl callers pass false and the lock is taken here.
 * am_stealth_mutex must be held by the caller.
 */
static int __am_hide_locked(bool scrub, bool have_module_mutex)
{
	struct module *mod = THIS_MODULE;
	int ret;

	if (am_hidden)
		return 0;

	if (!have_module_mutex) {
		if (!am_mod_mutex)
			return -ENOENT;
		mutex_lock(am_mod_mutex);
	}
	ret = am_probe_list(mod);
	if (!ret)
		ret = am_probe_kobj(mod);
	if (ret)
		goto out_unlock;

	am_saved_prev = mod->list.prev;
	am_saved_next = mod->list.next;
	am_saved_parent = mod->mkobj.kobj.parent;	/* kobject_del clears it */
	list_del(&mod->list);
	kobject_del(&mod->mkobj.kobj);

	if (scrub && !am_name_scrubbed) {
		memcpy(am_saved_name, mod->name, MODULE_NAME_LEN);
		memset(mod->name, 0, MODULE_NAME_LEN);
		am_name_scrubbed = true;
	}
	am_hidden = true;
	ret = 0;

out_unlock:
	if (!have_module_mutex)
		mutex_unlock(am_mod_mutex);
	return ret;
}

/* ioctl/init entry: wraps __am_hide_locked with the am lock. */
static int am_hide(bool scrub, bool have_module_mutex)
{
	int ret;

	mutex_lock(&am_stealth_mutex);
	ret = __am_hide_locked(scrub, have_module_mutex);
	mutex_unlock(&am_stealth_mutex);
	return ret;
}

/*
 * Core show. Order mirrors modhide v2: restore name, kobject_add (tolerate
 * -EEXIST), verify neighbors, relink. hidden stays true until relink lands,
 * so a partial restore is retried safely.
 */
static int __am_show_locked(bool have_module_mutex)
{
	struct module *mod = THIS_MODULE;
	struct list_head *node = &mod->list;
	int ret;

	if (!am_hidden)
		return 0;

	if (!have_module_mutex) {
		if (!am_mod_mutex)
			return -ENOENT;
		mutex_lock(am_mod_mutex);
	}

	if (am_name_scrubbed) {
		memcpy(mod->name, am_saved_name, MODULE_NAME_LEN);
		am_name_scrubbed = false;
	}
	ret = kobject_add(&mod->mkobj.kobj, am_saved_parent, "%s", mod->name);
	if (ret == -EEXIST) {
		/* Directory already present (e.g. retry after failed relink). */
		ret = 0;
	} else if (ret) {
		/* Half state: name restored, kobject missing. Retry converges. */
		goto out_unlock;
	}

	if (am_saved_prev->next != node || am_saved_next->prev != node) {
		ret = -EAGAIN;	/* neighbors changed while hidden; stay hidden */
		goto out_unlock;
	}
	list_add(node, am_saved_prev);
	am_hidden = false;
	ret = 0;

out_unlock:
	if (!have_module_mutex)
		mutex_unlock(am_mod_mutex);
	return ret;
}

/* exit path: module_mutex already held by delete_module. */
static int am_show_on_exit(void)
{
	int ret;

	mutex_lock(&am_stealth_mutex);
	ret = __am_show_locked(true);
	mutex_unlock(&am_stealth_mutex);
	return ret;
}

/* One-shot device detach. Already-open fds are unaffected (fops bound at open). */
static int am_detach_device(void)
{
	bool did = false;

	/*
	 * Decision is atomic under the am lock; the deregister itself runs
	 * outside it (misc_deregister takes misc_mtx internally and may sleep).
	 * A second entry sees dev_detached=true and returns — a second
	 * misc_deregister would list_del an already-removed miscdevice->list
	 * node (misc_list UAF). detach touches no module state, so it needs
	 * no module_mutex; global lock order is preserved everywhere.
	 */
	mutex_lock(&am_stealth_mutex);
	if (!am_dev_detached) {
		am_dev_detached = true;
		did = true;
	}
	mutex_unlock(&am_stealth_mutex);

	if (did)
		misc_deregister(&appmem_device);
	return 0;
}

static long am_ioctl_status(unsigned long arg)
{
	struct appmem_status st;

	mutex_lock(&am_stealth_mutex);
	st.abi_version = APPMEM_ABI_VERSION;
	st.hidden = am_hidden;
	st.dev_detached = am_dev_detached;
	st.name_scrubbed = am_name_scrubbed;
	st.reserved = 0;
	st.list_offset = am_list_offset;
	st.kobj_offset = am_kobj_offset;
	mutex_unlock(&am_stealth_mutex);

	if (copy_to_user((void __user *)arg, &st, sizeof(st)))
		return -EFAULT;
	return 0;
}

static long am_ioctl_hide(unsigned long arg)
{
	struct appmem_ctrl ctrl;

	if (copy_from_user(&ctrl, (void __user *)arg, sizeof(ctrl)))
		return -EFAULT;
	if (ctrl.reserved)
		return -EINVAL;
	return am_hide((ctrl.flags & APPMEM_F_SCRUB_NAME) != 0, false);
}

/* ---------------- original data path (unchanged semantics) ---------------- */

static int appmem_open(struct inode *inode, struct file *file)
{
	struct appmem_context *ctx;

	if (!capable(CAP_SYS_PTRACE))
		return -EPERM;
	ctx = kzalloc(sizeof(*ctx), GFP_KERNEL);
	if (!ctx)
		return -ENOMEM;
	mutex_init(&ctx->lock);
	file->private_data = ctx;
	return 0;
}

static int appmem_release(struct inode *inode, struct file *file)
{
	struct appmem_context *ctx = file->private_data;

	if (ctx->pid)
		put_pid(ctx->pid);
	kfree(ctx);
	return 0;
}

/* Caller holds ctx->lock. A referenced PID object prevents numeric PID reuse. */
static long appmem_bind_pid(struct appmem_context *ctx, void __user *arg)
{
	struct appmem_bind req;
	struct task_struct *task;
	struct mm_struct *mm;
	struct pid *pid;
	long ret = 0;

	if (copy_from_user(&req, arg, sizeof(req)))
		return -EFAULT;
	if (req.pid <= 0 || req.reserved)
		return -EINVAL;
	pid = find_get_pid(req.pid);
	if (!pid)
		return -ESRCH;
	task = get_pid_task(pid, PIDTYPE_PID);
	if (!task) {
		ret = -ESRCH;
		goto out_pid;
	}
	if (!am_mm_access) {
		put_task_struct(task);
		ret = -ENOENT;
		goto out_pid;
	}
	mm = am_mm_access(task, PTRACE_MODE_ATTACH_REALCREDS);
	put_task_struct(task);
	if (IS_ERR(mm)) {
		ret = PTR_ERR(mm);
		goto out_pid;
	}
	if (!mm) {
		ret = -ESRCH;
		goto out_pid;
	}
	mmput(mm);
	if (ctx->pid)
		put_pid(ctx->pid);
	ctx->pid = pid;
	return 0;
out_pid:
	put_pid(pid);
	return ret;
}

static long appmem_transfer(struct appmem_context *ctx, unsigned int cmd,
                            void __user *arg)
{
	struct appmem_xfer req;
	struct task_struct *task;
	struct mm_struct *mm;
	void __user *user_buffer;
	void *buffer;
	int count;
	long ret = 0;

	if (copy_from_user(&req, arg, sizeof(req)))
		return -EFAULT;
	if (!req.length || req.length > APPMEM_MAX_XFER || req.transferred)
		return -EINVAL;
	if (req.address > (u64)ULONG_MAX - req.length ||
	    req.buffer > (u64)ULONG_MAX - req.length)
		return -EOVERFLOW;
	if (!ctx->pid)
		return -ENOTCONN;
	user_buffer = (void __user *)(unsigned long)req.buffer;
	if (!access_ok(user_buffer, req.length))
		return -EFAULT;
	task = get_pid_task(ctx->pid, PIDTYPE_PID);
	if (!task)
		return -ESRCH;

	/* Recheck credentials and LSM policy for every operation, not only open. */
	if (!am_mm_access || !am_access_remote_vm) {
		put_task_struct(task);
		return -ENOENT;
	}
	mm = am_mm_access(task, PTRACE_MODE_ATTACH_REALCREDS);
	put_task_struct(task);
	if (IS_ERR(mm))
		return PTR_ERR(mm);
	if (!mm)
		return -ESRCH;
	buffer = kmalloc(req.length, GFP_KERNEL);
	if (!buffer) {
		ret = -ENOMEM;
		goto out_mm;
	}
	if (cmd == APPMEM_WRITE && copy_from_user(buffer, user_buffer, req.length)) {
		ret = -EFAULT;
		goto out_buffer;
	}

	/* No FOLL_FORCE: normal VMA read/write permissions remain in effect. */
	count = am_access_remote_vm(mm, (unsigned long)req.address, buffer,
				    req.length,
				    cmd == APPMEM_WRITE ? FOLL_WRITE : 0);
	if (count <= 0) {
		ret = count < 0 ? count : -EFAULT;
		goto out_buffer;
	}
	req.transferred = count;
	if (cmd == APPMEM_READ && copy_to_user(user_buffer, buffer, count))
		ret = -EFAULT;
	if (copy_to_user(arg, &req, sizeof(req)))
		ret = -EFAULT;
out_buffer:
	kfree(buffer);
out_mm:
	mmput(mm);
	return ret;
}

static long appmem_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	struct appmem_context *ctx = file->private_data;
	long ret;

	if (!capable(CAP_SYS_PTRACE))
		return -EPERM;

	/* Stealth control plane: no ctx->lock, no bind prerequisite. */
	switch (cmd) {
	case APPMEM_STATUS:
		return am_ioctl_status(arg);
	case APPMEM_HIDE:
		return am_ioctl_hide(arg);
	case APPMEM_DETACH:
		return am_detach_device();
	case APPMEM_BIND:
	case APPMEM_READ:
	case APPMEM_WRITE:
		break;
	default:
		return -ENOTTY;
	}

	if (mutex_lock_interruptible(&ctx->lock))
		return -ERESTARTSYS;
	if (cmd == APPMEM_BIND)
		ret = appmem_bind_pid(ctx, (void __user *)arg);
	else
		ret = appmem_transfer(ctx, cmd, (void __user *)arg);
	mutex_unlock(&ctx->lock);

	/* Bind succeeded: detach is safe now — the caller holds a working fd. */
	if (ret == 0 && cmd == APPMEM_BIND && am_detach_on_bind)
		am_detach_device();
	return ret;
}

#ifdef CONFIG_COMPAT
static long appmem_compat_ioctl(struct file *file, unsigned int cmd,
                                unsigned long arg)
{
    return appmem_ioctl(file, cmd, (unsigned long)compat_ptr(arg));
}
#endif

static const struct file_operations appmem_fops = {
    .owner = THIS_MODULE,
    .open = appmem_open,
    .release = appmem_release,
    .unlocked_ioctl = appmem_ioctl,
#ifdef CONFIG_COMPAT
    .compat_ioctl = appmem_compat_ioctl,
#endif
    .llseek = no_llseek,
};

static struct miscdevice appmem_device = {
    .minor = MISC_DYNAMIC_MINOR,
    .name = "mstd",		/* overridden by devname param before register */
    .fops = &appmem_fops,
    .mode = 0600,
};

static int __init appmem_init(void)
{
	int ret;

	ret = am_resolve_symbols();
	if (ret)
		pr_warn("mstd: symbol resolution failed (%d); hide and data path disabled\n",
			ret);

	appmem_device.name = am_devname;
	ret = misc_register(&appmem_device);
	if (ret)
		return ret;

	if (am_hide_on_load) {
		/* Without the mutex pointer the hide can never be undone: the
		 * show ioctl refuses, and the module is unfindable by name. */
		if (!am_mod_mutex) {
			misc_deregister(&appmem_device);
			return -ENOENT;
		}
		/*
		 * load_module holds module_mutex while calling init — pass true.
		 * On failure nothing was mutated (probe rejects before any
		 * change), so plain misc_deregister rollback is valid.
		 */
		ret = am_hide(am_scrub_on_hide, true);
		if (ret) {
			pr_warn("mstd: hide_on_load failed: %d\n", ret);
			misc_deregister(&appmem_device);
			return ret;
		}
		/* Success stays silent: no printk that outlives the hiding. */
	}
	return 0;
}

static void __exit appmem_exit(void)
{
	/*
	 * delete_module holds module_mutex — have_mutex=true variant.
	 * Restore visibility first (so module teardown paths that look the
	 * module up find it), then deregister only if never detached.
	 */
	if (am_hidden)
		am_show_on_exit();
	if (!am_dev_detached)
		misc_deregister(&appmem_device);
	am_dev_detached = true;	/* no other path may deregister after exit */
}

module_init(appmem_init);
module_exit(appmem_exit);
MODULE_LICENSE("GPL");
MODULE_VERSION(APPMEM_DRIVER_VERSION);
MODULE_DESCRIPTION("Generic memory access utility");
