// SPDX-License-Identifier: GPL-2.0
#include <linux/capability.h>
#include <linux/compat.h>
#include <linux/err.h>
#include <linux/fs.h>
#include <linux/init.h>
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
#include <linux/uaccess.h>
#include "appmem.h"

struct appmem_context {
    struct mutex lock;
    struct pid *pid;
};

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
    mm = mm_access(task, PTRACE_MODE_ATTACH_REALCREDS);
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
    mm = mm_access(task, PTRACE_MODE_ATTACH_REALCREDS);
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
    count = access_remote_vm(mm, (unsigned long)req.address, buffer,
                             req.length, cmd == APPMEM_WRITE ? FOLL_WRITE : 0);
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
    if (cmd != APPMEM_BIND && cmd != APPMEM_READ && cmd != APPMEM_WRITE)
        return -ENOTTY;
    if (mutex_lock_interruptible(&ctx->lock))
        return -ERESTARTSYS;
    if (cmd == APPMEM_BIND)
        ret = appmem_bind_pid(ctx, (void __user *)arg);
    else
        ret = appmem_transfer(ctx, cmd, (void __user *)arg);
    mutex_unlock(&ctx->lock);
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
    .name = "appmem",
    .fops = &appmem_fops,
    .mode = 0600,
};

static int __init appmem_init(void)
{
    return misc_register(&appmem_device);
}

static void __exit appmem_exit(void)
{
    misc_deregister(&appmem_device);
}

module_init(appmem_init);
module_exit(appmem_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Ptrace-policy checked application data memory interface");

/* synthetic subsequent edit */
