#!/usr/bin/env python3
"""Key spread per chapter, for every bank, on every build.

Every other gate in this repo asks whether an item is sound. None asks whether a
chapter is: twenty-five items all keyed A passed every gate because each one was
defensible alone. This prints the answer distribution of every chapter in every
item bank, names the bank as well as the chapter (two banks hold a chapter called
Neurology and they are not the same chapter), and flags a chapter where one
letter holds 40 per cent or more of the keys.

Informational by default; --strict exits 2 if any chapter is flagged.

usage: key_spread.py [--base URL] [--local] [--strict]
"""
import argparse, base64, collections, gzip, json, os, re, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
WT = "/tmp/w164"
BANKS = [("ug", "c:ug-items"), ("mrcp", "c:mrcp-items")]


def get(url):
    with urllib.request.urlopen(url, timeout=180) as r:
        return r.read()


def ugdata(raw):
    s = raw.decode("utf-8", "replace")
    m = re.search(r"__UGDATA\s*=\s*", s)
    if not m:
        return None
    return json.JSONDecoder().raw_decode(s[m.end():])[0]


def part(items_key, meta, key, base, local):
    ent = [x for x in meta["files"] if x["k"] == items_key][0]
    if local:
        raw = open(os.path.join(WT, ent["n"]), "rb").read()
    else:
        raw = get(base + ent["n"])
    pt = AESGCM(key).decrypt(base64.b64decode(ent["iv"]), raw, None)
    return json.loads(gzip.decompress(pt))


def spread(rows):
    c = collections.Counter(r.get("answer") for r in rows)
    counts = [c.get(i, 0) for i in range(5)]
    return counts


def natural(i):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(i))]


def longest_run(rows):
    """Longest run of one key letter in id order: what a student notices in ten questions."""
    best = 1
    cur = 1
    prev = None
    for r in sorted(rows, key=lambda x: natural(x.get("id"))):
        a = r.get("answer")
        if a == prev:
            cur += 1
            best = max(best, cur)
        else:
            cur = 1
            prev = a
    return best if rows else 0


def report(bank, rows, strict):
    by = collections.defaultdict(list)
    for r in rows:
        by[r.get("chapter") or "(no chapter)"].append(r)
    flagged = 0
    print(f"\n{bank}: {len(rows)} items, {len(by)} chapters")
    for name, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        counts = spread(rs)
        n = len(rs)
        top = max(counts)
        share = top / n if n else 0
        run = longest_run(rs)
        mark = ""
        if n >= 40 and share >= 0.40:
            mark = "  SKEW"
            flagged += 1
        print(f"  {bank} / {name!r}: {n} items, keys "
              f"{counts[0]}/{counts[1]}/{counts[2]}/{counts[3]}/{counts[4]}"
              f"  (A/B/C/D/E), largest {top} of {n} ({share:.0%}), longest run {run}{mark}")
    return flagged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://mtarekm.github.io/hematologyacademy/")
    ap.add_argument("--local", action="store_true", help="read the worktree's own files instead of the site")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()

    if a.local:
        html = open(os.path.join(WT, "index.html"), encoding="utf-8").read()
        meta = json.load(open(os.path.join(WT, "meta.json")))
    else:
        html = get(a.base + "index.html").decode()
        meta = json.loads(get(a.base + "meta.json"))

    flagged = 0
    m = re.search(r'<script src="\./(step1-[a-z0-9]+\.js)"></script>', html)
    if m:
        raw = open(os.path.join(WT, m.group(1)), "rb").read() if a.local else get(a.base + m.group(1))
        items = ugdata(raw)
        if items:
            flagged += report("step1", items, a.strict)

    key = base64.b64decode(open(KEY).read().strip())
    for bank, k in BANKS:
        try:
            items = part(k, meta, key, a.base, a.local)
        except Exception as exc:
            print(f"\n{bank}: could not read {k}: {exc}")
            continue
        if isinstance(items, list) and items and isinstance(items[0], dict):
            flagged += report(bank, items, a.strict)

    print(f"\nchapters flagged (one letter at 40 per cent or more, 40+ items): {flagged}")
    return 2 if (a.strict and flagged) else 0


if __name__ == "__main__":
    sys.exit(main())
