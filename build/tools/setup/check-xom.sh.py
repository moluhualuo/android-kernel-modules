import re, subprocess, sys, tempfile, os

p = "/mnt/d/xianmu/nh/android-kernel/build/out/peridot-6.1.138-android14-11-a16sdk36/host/scan-xom.sh"
src = open(p, encoding="utf-8").read()
m = re.search(r"<<'DEV'\n(.*?)\nDEV\n", src, re.S)
if not m:
    print("FAIL: heredoc 未找到"); sys.exit(1)
body = m.group(1)
tmp = tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False, encoding="utf-8")
tmp.write("#!/system/bin/sh\n" + body)
tmp.close()
r = subprocess.run(["sh", "-n", tmp.name], capture_output=True, text=True)
print("device 侧脚本 sh -n:", "OK" if r.returncode == 0 else "FAIL")
if r.returncode:
    print(r.stderr[:600])
os.unlink(tmp.name)
print(f"内嵌脚本 {len(body.splitlines())} 行")
