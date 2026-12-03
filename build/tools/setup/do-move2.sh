set -e
cd /mnt/d/xianmu/nh/android-kernel

# out/logs、out/research 与 build/logs、build/research 重复 —— 统一放 build/ 下
[ -f build/out/research/targets.json ] && mv -f build/out/research/targets.json build/research/
rm -rf build/out/logs build/out/research

# 一次性搬运脚本删掉；长期有用的两个校验器放 tools/ 顶层
rm -f build/tools/setup/organize.py build/tools/setup/reorganize.py build/tools/setup/part2.py
[ -f build/tools/setup/check-versions.py ] && mv -f build/tools/setup/check-versions.py build/tools/
[ -f build/tools/setup/verify-out.py ] && mv -f build/tools/setup/verify-out.py build/tools/

echo DONE
