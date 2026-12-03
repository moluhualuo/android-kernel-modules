#!/system/bin/sh
# deploy-file.sh <src> <dst>  —— 用 root 拷贝并修正属主/权限/标签
src="$1"
dst="$2"
if [ -z "$src" ] || [ -z "$dst" ]; then
	echo "usage: $0 <src> <dst>"
	exit 2
fi
cp "$src" "$dst" || { echo "cp failed"; exit 1; }
chown root:root "$dst" || echo "warn: chown failed"
chmod 700 "$dst" || echo "warn: chmod failed"
chcon u:object_r:adb_data_file:s0 "$dst" || echo "warn: chcon failed"
ls -lZ "$dst"
