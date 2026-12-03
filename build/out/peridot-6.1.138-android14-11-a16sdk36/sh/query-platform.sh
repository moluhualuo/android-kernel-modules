#!/system/bin/sh
echo "=== Android 版本真值 ==="
echo -n "ro.build.version.release = "; getprop ro.build.version.release
echo -n "ro.build.version.sdk     = "; getprop ro.build.version.sdk
echo -n "ro.build.version.incremental = "; getprop ro.build.version.incremental
echo -n "ro.product.device        = "; getprop ro.product.device
echo -n "ro.product.model         = "; getprop ro.product.model
echo -n "ro.build.fingerprint     = "; getprop ro.build.fingerprint
echo -n "ro.mi.os.version.name    = "; getprop ro.mi.os.version.name
echo -n "ro.mi.os.version.code    = "; getprop ro.mi.os.version.code
echo
echo "=== 内核 ==="
echo -n "uname -r = "; uname -r
echo -n "uname -m = "; uname -m
echo -n "uname -v = "; uname -v
echo
echo "=== 架构页大小 / 位数 ==="
getconf PAGESIZE 2>/dev/null
getconf LONG_BIT 2>/dev/null