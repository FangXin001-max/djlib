#!/usr/bin/env python3
"""flat.jsonl -> vip_folder.bin（XXTEA + DJLF 头，格式与客户端 dj_binParse 一致）

用法: python mkbin.py state/flat.jsonl vip_folder.bin
"""
import hashlib, json, struct, sys

KEY = [0x6A1F3C2B, 0x91D4E5F0, 0x3B7C8D2E, 0xC4A59617]
M = 0xFFFFFFFF
INP = sys.argv[1] if len(sys.argv) > 1 else "state/flat.jsonl"
OUT = sys.argv[2] if len(sys.argv) > 2 else "vip_folder.bin"


def xxtea_enc(v, k):
    n = len(v)
    if n < 2:
        return v
    rounds = 6 + 52 // n
    s = 0
    z = v[n - 1]
    v = v[:]
    for _ in range(rounds):
        s = (s + 0x9E3779B9) & M
        e = (s >> 2) & 3
        for p in range(n - 1):
            y = v[p + 1]
            mx = ((((z >> 5) ^ ((y << 2) & M)) + ((y >> 3) ^ ((z << 4) & M))) & M) ^ (((s ^ y) + ((k[(p & 3) ^ e] ^ z) & M)) & M)
            v[p] = (v[p] + mx) & M
            z = v[p]
        y = v[0]
        mx = ((((z >> 5) ^ ((y << 2) & M)) + ((y >> 3) ^ ((z << 4) & M))) & M) ^ (((s ^ y) + ((k[((n - 1) & 3) ^ e] ^ z) & M)) & M)
        v[n - 1] = (v[n - 1] + mx) & M
        z = v[n - 1]
    return v


def main():
    recs = []
    with open(INP, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
                i = int(o["id"])
                nf = str(o["folder"]).strip()
            except Exception:
                continue
            if i <= 0 or not nf:
                continue
            b = nf.encode("utf-8")
            if len(b) > 256:
                continue
            recs.append((i, b))
    recs = sorted(set(recs))

    body = struct.pack("<I", len(recs))
    for i, b in recs:
        body += struct.pack("<II", i, len(b)) + b
    while len(body) % 4:
        body += b"\0"

    h = hashlib.md5((b"".join(struct.pack("<I", i) + b for i, b in recs[:16])) + b"djlfv1").digest()
    iv = h[:16]
    k = [KEY[i] ^ struct.unpack("<I", iv[i * 4:i * 4 + 4])[0] for i in range(4)]
    words = list(struct.unpack("<%dI" % (len(body) // 4), body))
    enc = struct.pack("<%dI" % len(words), *xxtea_enc(words, k))
    out = b"DJLF" + struct.pack("<II", 1, len(body)) + iv + enc
    with open(OUT, "wb") as f:
        f.write(out)
    print(f"records {len(recs)} body {len(body)} file {len(out)} -> {OUT}")


if __name__ == "__main__":
    main()
