#!/usr/bin/env python3
"""raw.jsonl(上报) + data/lib.jsonl(历史累积) -> state/lib.jsonl(全量 id+folder) + state/flat.jsonl(每id最新一条)

规则:
  * 对外发布的加密库保持 (id, folder) 全量，与历史基线一致，不改变客户端命中行为。
  * state/flat.jsonl 只保留每 id 最新段（先比8位日期，再比 VIP 后缀，再比 hex），供排查/未来切换用。
  * 非法记录丢弃；同 (id,folder) 自动去重。
"""
import json, os, re, sys

RE = re.compile(r"^(20\d{6})-([0-9a-f]{7,64})(-VIP)?$", re.I)
# 上传型目录段：up + 6~9 位数字（可带子目录号），-VIP 可选
UP = re.compile(r"^up(\d{6,9})(-VIP)?$", re.I)
IN_RAW = sys.argv[1] if len(sys.argv) > 1 else "raw.jsonl"
HIST = sys.argv[2] if len(sys.argv) > 2 else "data/lib.jsonl"
OUT_ALL = sys.argv[3] if len(sys.argv) > 3 else "state/lib.jsonl"
OUT_FLAT = sys.argv[4] if len(sys.argv) > 4 else "state/flat.jsonl"


def parse(folder):
    m = RE.match(folder)
    if m:
        return (int(m.group(1)), 1 if m.group(3) else 0, m.group(2).lstrip("0"), folder)
    m = UP.match(folder)
    if m:
        # 上传型没有日期，排序键按最早处理，不影响发布的全量 pairs
        return (0, 1 if m.group(2) else 0, m.group(1), folder)
    return None


def load(path, strict):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            o["_strict"] = strict
            out.append(o)
    return out


def main():
    # 基线（历史库）不做格式校验，保证行为不变；上报数据必须过正则
    rows = load(HIST, False) + load(IN_RAW, True)
    pairs = set()     # (id, folder) 全量
    best = {}         # id -> (sortkey, folder)
    for r in rows:
        try:
            i = int(r["id"])
        except Exception:
            continue
        f = str(r.get("folder") or r.get("f") or "").strip()
        if i <= 0 or not f:
            continue
        if r.get("_strict"):
            k = parse(f)
            if not k:
                continue
        else:
            k = parse(f) or (0, 0, "", f)
        pairs.add((i, f))
        cur = best.get(i)
        if cur is None or k > cur[0]:
            best[i] = (k, f)

    os.makedirs(os.path.dirname(OUT_ALL) or ".", exist_ok=True)
    with open(OUT_ALL, "w", encoding="utf-8") as f:
        for i, fo in sorted(pairs):
            f.write(json.dumps({"id": i, "folder": fo}, ensure_ascii=False, separators=(",", ":")) + "\n")

    with open(OUT_FLAT, "w", encoding="utf-8") as f:
        for i in sorted(best):
            f.write(json.dumps({"id": i, "folder": best[i][1]}, ensure_ascii=False, separators=(",", ":")) + "\n")

    print(f"in={len(rows)} pairs={len(pairs)} ids={len(best)} -> {OUT_ALL}")


if __name__ == "__main__":
    main()
