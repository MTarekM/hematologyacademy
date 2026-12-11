#!/usr/bin/env python3
"""Retired-id filter and check, reading dev/retired-ids.json (122 ids from the authority record).

  check   fail loudly if a payload or packed chunk carries a retired id, or reuses a retired number
  filter  drop retired items from a payload before the merge sees them

  python3 dev/check_retired.py check  <file.json|file.jsonl|packed.js> [...]
  python3 dev/check_retired.py filter <in.json> <out.json>
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = json.load(open(os.path.join(HERE, "retired-ids.json")))
IDS = set(DOC["ids"])
EXACT_ONLY = {i for b in DOC.get("batches", []) if b.get("exact_only") for i in b.get("ids", [])}
NUM = {re.search(r"([0-9]+)$", i).group(1) for i in IDS
       if re.search(r"([0-9]+)$", i) and i not in EXACT_ONLY}


def rows_from(path):
    if path.endswith(".jsonl"):
        return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    raw = open(path, encoding="utf-8").read()
    m = re.search(r"window[.]__UGDATA[ ]*=[ ]*", raw)
    if m:
        return json.loads(raw[m.end():])
    d = json.loads(raw)
    if isinstance(d, dict):
        for k in ("items", "rows", "data"):
            if isinstance(d.get(k), list):
                return d[k]
        return [d]
    return d


def scan(rows):
    exact, reuse = set(), set()
    for r in rows:
        if not isinstance(r, dict):
            continue
        i = r.get("id")
        if not isinstance(i, str):
            continue
        if i in IDS:
            exact.add(i)
            continue
        m = re.search(r"([0-9]+)$", i)
        if m and m.group(1) in NUM:
            reuse.add(i)
    return sorted(exact), sorted(reuse)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    mode = argv[1]
    if mode == "check":
        bad = 0
        for p in argv[2:]:
            exact, reuse = scan(rows_from(p))
            note = "clean"
            if exact:
                note = "RETIRED PRESENT (%d): %s" % (len(exact), ", ".join(exact))
            if reuse:
                note += ("; " if exact else "") + "NUMBER REUSED (%d): %s" % (len(reuse), ", ".join(reuse))
            print("%-58s %s" % (os.path.basename(p)[:58], note))
            bad += len(exact) + len(reuse)
        return 1 if bad else 0
    if mode == "filter":
        rows = rows_from(argv[2])
        kept = [r for r in rows if not (isinstance(r, dict) and r.get("id") in IDS)]
        json.dump(kept, open(argv[3], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print("kept %d, dropped %d retired" % (len(kept), len(rows) - len(kept)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
