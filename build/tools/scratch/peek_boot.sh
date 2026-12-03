#!/bin/bash
P=/mnt/c/Users/Administrator/.dsh/attachments/v1/files/df/dfb05e468abe1d58220a6c6037c5015b70a4f2a35d88e9ff981b771ad82211ee/LUN4_boot_a.img
echo "=== header + kernel first 256 bytes ==="
xxd -s 0x0 -l 128 "$P"
xxd -s 0x1000 -l 256 "$P"
echo "=== scan first 2MB for known magics ==="
xxd -s 0x1000 -l 2097152 "$P" | grep -nE '1f8b|02214c18|04224d18|28b52ffd|5d0000' | head -10
echo "=== tail 128 bytes of partition ==="
xxd -s $((100663296 - 128)) "$P"
echo "=== entropy sample: count distinct bytes in kernel first 64K ==="
dd if="$P" bs=1 skip=4096 count=65536 2>/dev/null | od -An -tu1 -v | tr ' ' '\n' | grep -c . 
echo "=== first 32 bytes of kernel as ints ==="
dd if="$P" bs=1 skip=4096 count=32 2>/dev/null | od -An -tx1