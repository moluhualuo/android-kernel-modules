import re, os
SRC = "/root/kbuild/gki-6.1.138/.config"
DST = "/root/kbuild/gki-6.1.138/include/generated/autoconf.h"

out = ["/* generated from .config by hand (kconfig unavailable) */", ""]
n = 0
for raw in open(SRC, encoding="utf-8", errors="replace"):
    line = raw.rstrip("\n")
    if line.startswith("# CONFIG_") and line.endswith(" is not set"):
        continue
    m = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$", line)
    if not m:
        continue
    k, v = m.groups()
    if v == "y":
        out.append("#define %s 1" % k)
    elif v == "m":
        out.append("#define %s_MODULE 1" % k)
    elif v == "":
        continue
    else:
        out.append("#define %s %s" % (k, v))
    n += 1

os.makedirs(os.path.dirname(DST), exist_ok=True)
open(DST, "w").write("\n".join(out) + "\n")
print("wrote", DST, "defines:", n)
print("JUMP_LABEL:", [l for l in out if "JUMP_LABEL" in l])