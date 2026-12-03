set -e
cd /mnt/d/xianmu/nh/android-kernel

# ---- 1) 源码归入 src/
mkdir -p src
[ -d appmem-module ] && mv appmem-module src/mstd
[ -d appmem ] && mv appmem src/mstd-legacy
[ -d modhide ] && mv modhide src/modhide
[ -d module-conversion ] && mv module-conversion src/module-conversion

# ---- 2) 报告归入 reports/
mkdir -p reports
[ -d output ] && mv output reports/module-visibility-20261105
[ -f VERIFICATION.txt ] && mv VERIFICATION.txt reports/VERIFICATION-root.txt

# ---- 3) 顶层散落的 py 归入 build/tools/
mkdir -p build/tools
[ -f collect_profile.py ] && mv collect_profile.py build/tools/
[ -f test_collect_profile.py ] && mv test_collect_profile.py build/tools/

# ---- 4) 一次性整理脚本自身收进 build/tools/setup/
mkdir -p build/tools/setup
for f in organize.py reorganize.py part2.py check-versions.py verify-out.py; do
  [ -f "build/$f" ] && mv "build/$f" build/tools/setup/
done

# ---- 5) 清掉字节码缓存与临时扫描脚本
rm -rf __pycache__ src/*/__pycache__ build/tools/setup/__pycache__ 2>/dev/null || true
rm -f build/.scanrefs.sh build/.scanrefs2.sh build/.syntax.sh 2>/dev/null || true

echo "DONE"
