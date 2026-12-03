#!/usr/bin/env bash
# gen_v2_artifacts.sh — 生成 v2 四件套：DIFF patch + VERIFICATION + ROLLBACK + 哈希
# 在 modhide/ 目录下执行：bash gen_v2_artifacts.sh
set -euo pipefail
cd "$(dirname "$0")"

FILES="modhide.h modhide.c modhidectl.c verify_source.py REPORT.md Makefile Kbuild hide_probe.sh"
DIFFOUT="DIFF.v2-module-mutex-and-detach.patch"
VERIF="VERIFICATION-v2.txt"
ROLLBACK="ROLLBACK-v2.sh"

# 1) DIFF：baseline → 当前（逐文件 unified diff 拼接）
: > "$DIFFOUT"
for f in $FILES; do
  if [ -f "baseline/$f" ]; then
    diff -u "baseline/$f" "$f" >> "$DIFFOUT" || true
  else
    echo "--- /dev/null" >> "$DIFFOUT"
    echo "+++ ./$f" >> "$DIFFOUT"
    diff -u /dev/null "$f" >> "$DIFFOUT" || true
  fi
done

# 2) ROLLBACK：从 baseline 恢复全部文件并打印校验
cat > "$ROLLBACK" <<'EOF'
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
EOF
chmod +x "$ROLLBACK"

# 3) VERIFICATION：契约检查输出 + 前后哈希 + 文件清单
{
  echo "VERIFICATION — modhide v2 (module_mutex + detach_dev)"
  echo "date: $(date -Is 2>/dev/null || date)"
  echo
  echo "== 1. baseline 原始哈希（Copy-first 存档）=="
  cat baseline/SHA256SUMS
  echo
  echo "== 2. 修改后哈希（当前文件）=="
  sha256sum $FILES
  echo
  echo "== 3. 契约检查 python verify_source.py . =="
  python verify_source.py . 2>&1 || true
  echo "exit=$?"
  echo
  echo "== 4. diff 统计（baseline -> v2）=="
  diffstat "$DIFFOUT" 2>/dev/null || diff -u baseline/modhide.c modhide.c | grep -c '^[+-][^+-]' || true
  echo
  echo "== 5. 未执行项（NOT RUN）=="
  echo "- 交叉编译 modhide.ko / modhidectl：本机无 gcc/clang/make（实测 absent）"
  echo "- 真机加载与前后可见性对比：无 ADB 就绪设备"
  echo "  下一步：make modules KDIR=<内核输出目录> && make tool TOOL_CC=aarch64-linux-gnu-gcc"
  echo
  echo "== 6. 回滚 =="
  echo "bash ROLLBACK-v2.sh   # 从 baseline/ 恢复 v1 全部文件并校验哈希"
} > "$VERIF"

echo "generated:"
ls -l "$DIFFOUT" "$VERIF" "$ROLLBACK"
