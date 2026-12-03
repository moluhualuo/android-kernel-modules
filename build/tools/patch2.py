p = '/root/build/modhide/modhide.c'
s = open(p).read()
old = '\tif (mp)\n\t\tsysfs_create_group(&mod->mkobj.kobj, &mp->grp);\n\tif (sa)\n\t\tsysfs_create_group(&mod->mkobj.kobj, &sa->grp);'
new = ('\tint r = 0;\n\n'
       '\tif (mp)\n'
       '\t\tr |= sysfs_create_group(&mod->mkobj.kobj, &mp->grp);\n'
       '\tif (sa)\n'
       '\t\tr |= sysfs_create_group(&mod->mkobj.kobj, &sa->grp);\n'
       '\tif (r)\n'
       '\t\tpr_debug(MH_TAG "sysfs group restore rc=%d\\n", r);')
assert old in s, 'target block not found'
open(p, 'w').write(s.replace(old, new, 1))
print('ok')
