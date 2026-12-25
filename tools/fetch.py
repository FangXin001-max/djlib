#!/usr/bin/env python3
"""从 Cloudflare KV 拉取各客户端上报的补库数据 -> raw.jsonl + keys.txt(待确认删除的 key)

走 api.cloudflare.com 的 KV REST 接口（国内可达），不依赖 *.workers.dev。

环境变量:
  CF_ACCOUNT_ID   账户 ID
  CF_API_TOKEN    API Token（需要 Workers KV Storage 读+写，或至少读）
  KV_NAMESPACE    KV namespace id

用法: python fetch.py [raw.jsonl] [keys.txt]
"""
import concurrent.futures as cf
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ACC = os.environ.get("CF_ACCOUNT_ID", "").strip()
TOK = os.environ.get("CF_API_TOKEN", "").strip()
NS = (os.environ.get("KV_NAMESPACE") or os.environ.get("KV_NS") or "").strip()
PREFIX = os.environ.get("KV_PREFIX", "b:")
OUT = sys.argv[1] if len(sys.argv) > 1 else "raw.jsonl"
OUT_KEYS = sys.argv[2] if len(sys.argv) > 2 else "keys.txt"

if not ACC or not TOK or not NS:
    sys.exit("need CF_ACCOUNT_ID / CF_API_TOKEN / KV_NAMESPACE")

BASE = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/storage/kv/namespaces/{NS}"


def api(url, method="GET", body=None):
    data = None
    headers = {"Authorization": f"Bearer {TOK}"}
    if body is not None:
        data = body.encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"), strict=False)
    except urllib.error.HTTPError as e:
        return {"success": False, "errors": [{"message": f"HTTP {e.code} {e.read()[:200]!r}"}]}


def list_keys():
    names, cursor = [], None
    while True:
        q = {"prefix": PREFIX, "limit": "1000"}
        if cursor:
            q["cursor"] = cursor
        d = api(f"{BASE}/keys?" + urllib.parse.urlencode(q))
        if not d.get("success"):
            sys.exit(f"list failed: {d.get('errors')}")
        names.extend(k["name"] for k in d.get("result") or [])
        cursor = (d.get("result_info") or {}).get("cursor")
        if not cursor:
            break
    return names


def get_value(name):
    req = urllib.request.Request(
        f"{BASE}/values/{urllib.parse.quote(name, safe='')}",
        headers={"Authorization": f"Bearer {TOK}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return name, r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return name, None


def iter_rows(raw):
    """单条 {id,folder} 或批量 {items:[{id,folder}...]} 都吃"""
    try:
        o = json.loads(raw, strict=False)
    except Exception:  # noqa: BLE001
        return []
    if isinstance(o, dict):
        if isinstance(o.get("items"), list):
            return [x for x in o["items"] if isinstance(x, dict)]
        return [o]
    if isinstance(o, list):
        return [x for x in o if isinstance(x, dict)]
    return []


def main():
    names = list_keys()
    print(f"pending keys: {len(names)}", flush=True)
    rows, ok_keys, bad = [], [], 0
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        for i, (name, raw) in enumerate(ex.map(get_value, names), 1):
            if not raw:
                bad += 1
                continue
            got = iter_rows(raw)
            if not got:
                bad += 1
                continue
            for o in got:
                try:
                    oid = int(o.get("id"))
                except Exception:  # noqa: BLE001
                    continue
                folder = str(o.get("folder") or o.get("f") or "").strip()
                if oid > 0 and folder:
                    rows.append({"id": oid, "folder": folder})
            ok_keys.append(name)
            if i % 200 == 0:
                print(f"  read {i}/{len(names)}", flush=True)

    with open(OUT, "w", encoding="utf-8") as f:
        for x in rows:
            f.write(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n")
    with open(OUT_KEYS, "w", encoding="utf-8") as f:
        for k in ok_keys:
            f.write(k + "\n")
    print(f"rows={len(rows)} keys_ok={len(ok_keys)} keys_bad={bad} -> {OUT}, {OUT_KEYS}")


if __name__ == "__main__":
    main()
