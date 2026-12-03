cd /root/kbuild/gki-6.1.138 || exit 1
echo '=== check_vma_flags ==='
sed -n '/^static int check_vma_flags/,/^}/p' mm/gup.c
