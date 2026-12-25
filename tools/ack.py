#!/usr/bin/env python3
"""合并成功并推送后，删除已消费的 KV key（bulk delete，单批最多 10000）

用法: python ack.py keys.txt
环境变量: CF_ACCOUNT_ID, CF_API_TOKEN, KV_NAMESPACE
"""
import json
import os
import sys
import urllib.error
import urllib.request

ACC = os.environ.get("CF_ACCOUNT_ID", "").strip()
TOK = os.environ.get("CF_API_TOKEN", "").strip()
NS = (os.environ.get("KV_NAMESPACE") or os.environ.get("KV_NS") or "").strip()
PATH = sys.argv[1] if len(sys.argv) > 1 else "keys.txt"

if not ACC or not TOK or not NS:
    sys.exit("need CF_ACCOUNT_ID / CF_API_TOKEN / KV_NAMESPACE")

BASE = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/storage/kv/namespaces/{NS}"
if not os.path.exists(PATH):
    print("no keys file, skip")
    sys.exit(0)

keys = [ln.strip() for ln in open(PATH, encoding="utf-8") if ln.strip()]
total = 0
for i in range(0, len(keys), 10000):
    chunk = keys[i : i + 10000]
    req = urllib.request.Request(
        f"{BASE}/bulk",
        data=json.dumps(chunk).encode("utf-8"),  # KV bulk delete 要的是裸数组
        headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json"},
        method="DELETE",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read().decode("utf-8"), strict=False)
    except urllib.error.HTTPError as e:
        sys.exit(f"ack failed: HTTP {e.code} {e.read()[:300]!r}")
    if not d.get("success"):
        sys.exit(f"ack failed: {d.get('errors')}")
    total += len(chunk)
print(f"deleted {total} keys")
