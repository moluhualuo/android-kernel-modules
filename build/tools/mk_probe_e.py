import re
line = open('/tmp/probe.sh').read().strip()
e = line.replace('-c -o /tmp/probe.o', '-E')
open('/tmp/probe_e.sh', 'w').write(e + '\n')
# 也做一个只保留 -I/-include/-D 的极简版
minimal = ("clang -nostdinc -I./arch/arm64/include -I./arch/arm64/include/generated -I./include "
           "-include ./include/linux/compiler-version.h -include ./include/linux/kconfig.h "
           "-include ./include/linux/compiler_types.h -D__KERNEL__ -DMODULE -E /tmp/probe.c")
open('/tmp/probe_min.sh', 'w').write(minimal + '\n')
print("ok")