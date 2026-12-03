cd /mnt/d/xianmu/nh/android-kernel || exit 1
find . -maxdepth 3 -type d \
  | grep -v 'build/vmods' \
  | grep -v 'build/refgki' \
  | grep -v 'artifacts/init_boot' \
  | grep -v 'tools/scratch' \
  | grep -v 'baseline' \
  | grep -v 'fixtures' \
  | grep -v '/runs' \
  | grep -v 'module-visibility-20261105-223946' \
  | sort
