cd /mnt/d/xianmu/nh/android-kernel/build || exit 1
python3 - <<'PY'
import ast
src = open("reorganize.py").read()
ast.parse(src)
print("syntax ok")
PY
