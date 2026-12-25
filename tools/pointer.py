#!/usr/bin/env python3
"""生成 pointer.json（客户端先拉这个，比 ver 再决定是否下载 bin）

用法: python pointer.py <ver> <bin文件> [owner/repo]
"""
import hashlib, json, os, sys

ver = sys.argv[1] if len(sys.argv) > 1 else "0"
path = sys.argv[2] if len(sys.argv) > 2 else "vip_folder.bin"
repo = sys.argv[3] if len(sys.argv) > 3 else "FangXin001-max/djlib"
name = os.path.basename(path)

raw = open(path, "rb").read()
md5 = hashlib.md5(raw).hexdigest().upper()
# 注意：body 是 XXTEA 密文，条数不能从 bin 里读，取自 flat.jsonl 行数
count = 0
flat = sys.argv[4] if len(sys.argv) > 4 else "state/flat.jsonl"
if os.path.exists(flat):
    with open(flat, encoding="utf-8") as f:
        count = sum(1 for ln in f if ln.strip())
if not count:
    with open("state/lib.jsonl", encoding="utf-8") as f:
        count = sum(1 for ln in f if ln.strip())

obj = {
    "ver": ver,
    "count": count,
    "size": len(raw),
    "md5": md5,
    "jsdelivr": f"https://cdn.jsdelivr.net/gh/{repo}@main/{name}",
    "raw": f"https://raw.githubusercontent.com/{repo}/main/{name}",
    "aka": "",
    "updated": ver[:8],
}
with open("pointer.json", "w", encoding="utf-8") as f:
    json.dump(obj, f, ensure_ascii=False, indent=1)
print(json.dumps(obj, ensure_ascii=False))
