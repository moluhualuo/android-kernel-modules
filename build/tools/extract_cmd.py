import re
p = '/root/build/modhide/.modhide.mod.o.cmd'
s = open(p).read()
m = re.search(r'cmd_/root/build/modhide/modhide\.mod\.o := (.*)', s)
line = m.group(1)
print("has_jump_in_autoconf:", open('/root/kbuild/gki-6.1.138/include/generated/autoconf.h').read().count('CONFIG_JUMP_LABEL'))
line2 = line.replace('/root/build/modhide/modhide.mod.c', '/tmp/probe.c').replace('/root/build/modhide/modhide.mod.o', '/tmp/probe.o')
open('/tmp/probe.sh', 'w').write(line2 + '\n')
print(line2[:400])