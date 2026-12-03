#!/bin/bash
# Full rebuild: delete EVERY object (not just the .ko) so that hello.o /
# modhide.o / appmem.o are recompiled under the current .config.
# Skipping them is what produced a .ko whose code thinks sizeof(struct
# module)==1024 while its __this_module section was emitted at 1088.
set -u
K=/root/kbuild/gki-6.1.138
MK="make -C $K ARCH=arm64 LLVM=1"

for d in /root/build/hello /root/build/modhide /root/build/appmem; do
  echo "==================== $d"
  cd "$d" || exit 1
  rm -f ./*.o ./*.ko ./*.mod ./*.mod.c ./*.usyms ./*.symvers ./*.order ./.*.cmd ./Module.symvers ./modules.order
  ls -la | sed -n '1,12p'
done

echo "==================== build hello"
cd /root/build/hello && timeout 600 $MK M=/root/build/hello modules -j8 > /tmp/b_hello.log 2>&1
echo "rc=$?"; tail -4 /tmp/b_hello.log

echo "==================== build modhide"
cd /root/build/modhide && timeout 600 $MK M=/root/build/modhide modules -j8 > /tmp/b_modhide.log 2>&1
echo "rc=$?"; tail -4 /tmp/b_modhide.log

echo "==================== build appmem/mstd"
cd /root/build/appmem && timeout 600 $MK M=/root/build/appmem CONFIG_APPMEM_DEBUG=m modules -j8 > /tmp/b_appmem.log 2>&1
echo "rc=$?"; tail -4 /tmp/b_appmem.log

echo "==================== verify"
for f in /root/build/hello/hello.ko /root/build/hello/hello_misc.ko /root/build/modhide/modhide.ko /root/build/appmem/mstd.ko; do
  [ -f "$f" ] || { echo "MISSING $f"; continue; }
  tm=$(readelf -S -W "$f" | awk '/\.gnu\.linkonce\.this_module/ {print $6}')
  echo "$f size=$(stat -c%s "$f") this_module=0x$tm"
done