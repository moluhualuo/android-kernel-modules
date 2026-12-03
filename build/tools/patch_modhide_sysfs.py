import shutil, sys, time
p = '/root/build/modhide/modhide.c'
s = open(p).read()
if 'mh_restore_sysfs_groups' in s:
    print('already patched')
    sys.exit(0)
shutil.copy2(p, p + '.bak-' + time.strftime('%H%M%S'))

helper = '''/*
 * kobject_del() 会把 /sys/module/<name> 整棵 kernfs 子树一起销毁，但
 * module_param_attrs / module_sect_attrs 这两个结构体仍挂在 struct module
 * 上（内核不释放它们）。show 时只 kobject_add() 重建根目录，两个 group 的
 * kernfs 节点不会自动回来，于是 rmmod 走 mod_sysfs_teardown() 时
 * sysfs_remove_group() 找不到 'parameters' / 'sections' 而 WARN，留下
 * Call trace（对隐蔽性工程等于自曝）。这里在重建根目录后把两个 group
 * 重新挂回去，只读结构前缀，不改变内核所有权。
 */
struct mh_param_attrs {
\tunsigned int num;
\tstruct attribute_group grp;
};

struct mh_sect_attrs {
\tstruct attribute_group grp;
\tunsigned int nsections;
};

static void mh_restore_sysfs_groups(struct module *mod)
{
\tstruct mh_param_attrs *mp = (struct mh_param_attrs *)mod->mkobj.mp;
\tstruct mh_sect_attrs *sa = (struct mh_sect_attrs *)mod->sect_attrs;

\tif (mp)
\t\tsysfs_create_group(&mod->mkobj.kobj, &mp->grp);
\tif (sa)
\t\tsysfs_create_group(&mod->mkobj.kobj, &sa->grp);
}

'''

anchor = 'static int __mh_show(bool have_module_mutex)'
assert anchor in s, 'anchor missing'
s = s.replace(anchor, helper + anchor, 1)

old = '''\tret = kobject_add((struct kobject *)mh.kobj,
\t\t\t  (struct kobject *)mh.kobj_parent, NULL);
\tif (ret && ret != -EEXIST)
\t\tgoto out_unlock;
'''
new = '''\tret = kobject_add((struct kobject *)mh.kobj,
\t\t\t  (struct kobject *)mh.kobj_parent, NULL);
\tif (ret && ret != -EEXIST)
\t\tgoto out_unlock;

\t/* 根目录回来后补挂 parameters / sections 两个 group。 */
\tmh_restore_sysfs_groups(THIS_MODULE);
'''
assert old in s, 'kobject_add block missing'
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('patched ok')
