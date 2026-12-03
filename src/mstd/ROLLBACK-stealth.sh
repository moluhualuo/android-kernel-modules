#!/usr/bin/env bash
# Restore appmem-module v1 (pre-stealth) from baseline/.
# Re-apply v2 later with: git -c core.autocrlf=false apply DIFF.stealth.patch
set -euo pipefail
cd "$(dirname "$0")"
for f in appmem.c appmem.h appmemctl.c Kbuild Kconfig; do
  cp -f "baseline/$f" "$f"
done
echo "restored from baseline/"
