#!/usr/bin/env python3
"""解析 abi_gki_aarch64.stg，打印指定 struct 的成员布局。"""
import re, sys

PATH = "/root/kbuild/gki-6.1.138/android/abi_gki_aarch64.stg"
txt = open(PATH, encoding="utf-8", errors="replace").read()

# 1) member 定义
mem = {}
for m in re.finditer(
    r'member \{\s*id: (0x[0-9a-f]+)\s*name: "([^"]*)"\s*type_id: (0x[0-9a-f]+)([^}]*)\}',
    txt,
):
    mid, name, tid, rest = m.groups()
    off = re.search(r"offset: (\d+)", rest)
    bit = re.search(r"bitfield_offset: (\d+)", rest)
    mem[int(mid, 16)] = dict(
        name=name, tid=int(tid, 16),
        off=int(off.group(1)) if off else None,
        bit=int(bit.group(1)) if bit else None,
    )

# 2) struct_union 块
blocks = {}
for m in re.finditer(r"struct_union \{\s*(.*?)\n\}\n", txt, re.S):
    body = m.group(1)
    sid = re.search(r"id: (0x[0-9a-f]+)", body)
    name = re.search(r'name: "([^"]*)"', body)
    size = re.search(r"bytesize: (\d+)", body)
    kind = re.search(r"kind: (\w+)", body)
    if not (sid and name and size):
        continue
    ids = [int(x, 16) for x in re.findall(r"member_id: (0x[0-9a-f]+)", body)]
    blocks[name.group(1)] = dict(
        id=int(sid.group(1), 16), size=int(size.group(1)),
        kind=kind.group(1) if kind else "?", ids=ids,
    )

def dump(name):
    b = blocks.get(name)
    if not b:
        cands = [k for k in blocks if name in k]
        print(f"!! no exact match for {name!r}; candidates: {cands[:8]}")
        return
    print(f"== {name}  id={b['id']:#x} kind={b['kind']} bytesize={b['size']} members={len(b['ids'])}")
    for i, mid in enumerate(b["ids"]):
        d = mem.get(mid)
        if not d:
            print(f"  {i:2d}  <member {mid:#x} not found>")
            continue
        extra = ""
        if d["bit"] is not None:
            extra = f" (bitfield {d['bit']})"
        print(f"  {i:2d} off={str(d['off']):<5} {d['name']}{extra}")

for target in sys.argv[1:] or ["module"]:
    dump(target)