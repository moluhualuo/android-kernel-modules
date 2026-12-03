#!/usr/bin/env bash
# ROLLBACK-v2.sh — 把 modhide/ 恢复到 v1（baseline/）状态
set -euo pipefail
cd "$(dirname "$0")"
for f in modhide.h modhide.c modhidectl.c verify_source.py REPORT.md Makefile Kbuild hide_probe.sh; do
  if [ -f "baseline/$f" ]; then
    cp -f "baseline/$f" "$f"
    echo "restored: $f"
  fi
done
if [ -f baseline/SHA256SUMS ]; then
  (cd baseline && sha256sum -c SHA256SUMS) || { echo "HASH MISMATCH — baseline 受损，勿继续"; exit 1; }
fi
echo "rollback done: modhide/ is now v1 (baseline)"
