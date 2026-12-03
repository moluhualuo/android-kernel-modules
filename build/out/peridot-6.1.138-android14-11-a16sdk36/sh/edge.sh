#!/system/bin/sh
D=/data/local/tmp
C=$D/appmemctl
P=$(pidof com.android.systemui | awk '{print $1}')
t() { desc=$1; shift; printf '%-34s -> ' "$desc"; out=$("$@" 2>&1); rc=$?; echo "rc=$rc  ${out%$'\n'*}"; }
echo "[edge cases]"
t "kernel addr 0xffffffc0095d8158" $C $P read 0xffffffc0095d8158 16
t "non-canonical 0x0000ffffffffffff" $C $P read 0x0000ffffffffffff 16
t "unmapped 0x1" $C $P read 0x1 16
t "unmapped 0xdead0000" $C $P read 0xdead0000 16
t "pid 1 (init) 0x5f0000000000" $C 1 read 0x5f0000000000 16
t "len 65536 (max ok)" sh -c "$C $P read 0x2000000 65536 | wc -c"
t "len 65537" $C $P read 0x2000000 65537
t "len 0" $C $P read 0x2000000 0
t "pid 999999 (nonexistent)" $C 999999 read 0x2000000 16
t "write to unmapped" $C $P write 0xdead0000 aabbccdd