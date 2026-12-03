#!/usr/bin/env bash
# Generate v2 stealth artifacts for appmem-module: DIFF, VERIFICATION, ROLLBACK.
# Run from anywhere; paths are resolved against this script's directory.
set -euo pipefail
cd "$(dirname "$0")"

BASE=baseline
OUT=.

echo "== file inventory =="
ls -l appmem.c appmem.h appmemctl.c Kbuild Kconfig verify_source.py REPORT-STEALTH.md

echo
echo "== DIFF =="
: > DIFF.stealth.patch
for f in appmem.c appmem.h appmemctl.c Kbuild Kconfig; do
  diff -u "$BASE/$f" "$f" >> DIFF.stealth.patch || true
done
ls -l DIFF.stealth.patch

echo
echo "== ROLLBACK script =="
cat > ROLLBACK-stealth.sh <<'EOF'
#!/usr/bin/env bash
# Restore appmem-module v2 stealth files from baseline/. Run from appmem-module/.
set -euo pipefail
cd "$(dirname "$0")"
for f in appmem.c appmem.h appmemctl.c Kbuild Kconfig; do
  cp -f "baseline/$f" "$f"
done
echo "restored from baseline/"
EOF
chmod +x ROLLBACK-stealth.sh

echo
echo "== VERIFICATION =="
{
  echo "appmem-module stealth v2 VERIFICATION"
  echo "date: $(date -Iseconds)"
  echo
  echo "[hashes] current (v2):"
  sha256sum appmem.c appmem.h appmemctl.c Kbuild Kconfig verify_source.py REPORT-STEALTH.md
  echo
  echo "[hashes] baseline (v1):"
  (cd "$BASE" && sha256sum appmem.c appmem.h appmemctl.c Kbuild Kconfig check_module_env.py)
  echo
  echo "[contract] verify_source.py:"
  python verify_source.py . && echo "contract result: ALL PASS (exit 0)"
} > VERIFICATION-stealth.txt 2>&1
tail -3 VERIFICATION-stealth.txt
echo "artifacts done: DIFF.stealth.patch ROLLBACK-stealth.sh VERIFICATION-stealth.txt"
