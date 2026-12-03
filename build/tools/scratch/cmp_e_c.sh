#!/bin/bash
cd /root/kbuild/gki-6.1.138 || exit 1
# 从 probe.sh 抽出纯 flags（去掉 -c -o 输出 输入）
sed 's#-c -o /tmp/probe.o /tmp/probe.c##' /tmp/probe.sh > /tmp/flags.txt
FLAGS=$(cat /tmp/flags.txt)
echo "# autoconf JUMP: $(grep -c 'define CONFIG_JUMP_LABEL' include/generated/autoconf.h)"
eval "$FLAGS -E /tmp/probe.c" > /tmp/xx.i 2>/tmp/xx.i.err
echo "E_jump=$(grep -c jump_entries /tmp/xx.i)  E_err=$(wc -l < /tmp/xx.i.err)"
eval "$FLAGS -c -o /tmp/xx.o /tmp/probe.c" 2>/tmp/xx.o.err
echo "C_err=$(wc -l < /tmp/xx.o.err)"
readelf -s /tmp/xx.o 2>/dev/null | grep ' probe$'
echo "# dm JUMP: $(eval "$FLAGS -dM -E /tmp/probe.c" 2>/dev/null | grep -c 'define CONFIG_JUMP_LABEL')"