#!/system/bin/sh
# relocate-tools.sh — 把 /data/local/tmp 里的工具搬到 /data/adb/mstd/tools
#
# 动机（实测证据 build/research/oem/ace/ALIGN-mstd-vs-libtersafe.md §三）：
#   /data/local/tmp 的标签是 shell_data_file，设备 sepolicy 里有
#     (allow untrusted_app_all shell_data_file (file (ioctl read getattr lock map open watch watch_reads)))
#     (allow untrusted_app_all shell_data_file (dir  (ioctl read getattr lock open watch watch_reads search)))
#   且 base_typeattr_491 那条 neverallow 排除了 appdomain，不构成约束。
#   => 任何 targetSdk>=28 的游戏进程都能 opendir + open 这个目录。
#   libtersafe.so 的检查项里明确包含 /data/local/tmp/ 可疑目录。
#
#   /data/adb 是 adb_data_file + drwx------ root root，
#   sepolicy 里 untrusted_app_all 对 adb_data_file 零 allow（实测 grep 无结果）。
#
# 行为：
#   1. 只对文本文件做路径重写（二进制 sed 会破坏 aarch64 机器码）
#   2. mv 而不是 cp，避免残留
#   3. 保留执行位
#   4. 打印搬迁前后对照

set -u

SRC=/data/local/tmp
DST=/data/adb/mstd/tools

echo "=== before ==="
echo "src entries: $(ls -A $SRC 2>/dev/null | wc -l)"
echo "dst exists:  $([ -d $DST ] && echo yes || echo no)"

mkdir -p "$DST" || { echo "FATAL: mkdir $DST"; exit 1; }
chmod 700 /data/adb/mstd "$DST"
chcon u:object_r:adb_data_file:s0 "$DST" 2>/dev/null || true

# 文本文件清单：grep -Il '' 对二进制返回空
n_text=0
n_bin=0
n_fail=0

cd "$SRC" || { echo "FATAL: cd $SRC"; exit 1; }

for f in $(ls -A); do
	[ "$f" = "." ] && continue
	[ "$f" = ".." ] && continue

	if [ -f "$f" ] && grep -Il '' "$f" >/dev/null 2>&1; then
		# 文本：重写路径。旧路径可能出现在注释、变量、usage 里，全改。
		sed -i "s#$SRC#$DST#g" "$f" 2>/dev/null
		n_text=$((n_text + 1))
	else
		n_bin=$((n_bin + 1))
	fi
done

echo "=== classify ==="
echo "text files rewritten: $n_text"
echo "binary files kept:    $n_bin"

# 搬迁
for f in $(ls -A); do
	[ "$f" = "." ] && continue
	[ "$f" = ".." ] && continue
	if mv "$f" "$DST/$f" 2>/dev/null; then
		:
	else
		echo "MOVE FAILED: $f"
		n_fail=$((n_fail + 1))
	fi
done

echo "=== after ==="
echo "src entries: $(ls -A $SRC 2>/dev/null | wc -l)"
echo "dst entries: $(ls -A $DST 2>/dev/null | wc -l)"
echo "move failures: $n_fail"

# 交叉校验：两边数量必须对上搬迁前
echo "=== labels ==="
ls -ldZ "$DST" 2>/dev/null
ls -Zd "$DST"/* 2>/dev/null | awk '{print $1, $NF}' | sort | uniq -c | head -5

# 确认残留路径引用已清零
echo "=== residual /data/local/tmp refs in text files ==="
grep -rl "$SRC" "$DST" 2>/dev/null | head -10
echo "count: $(grep -rl "$SRC" "$DST" 2>/dev/null | wc -l)"

echo "=== done ==="
