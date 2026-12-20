#!/usr/bin/env python3
"""Served-versus-branch census.

For every id a delta would touch, print what served holds now and what the delta
would write, side by side, field by field. Nothing here writes or deploys.

usage: served_vs_branch_census.py --served SERVED.json --delta DELTA.json
       [--label NAME] [--part PART] [--live] [--out CSV] [--full-md MD]

Every run prints which served dump it measured against, that dump's sha256 and
item count, and the part name it was told it came from. With --live it also
fetches meta.json and index.html and prints what the site serves right now, so a
census run before a deploy cannot be mistaken for one after it: a dump whose
part has been retired is marked STALE.

Delta shapes accepted: a list of item objects (must carry id), a list of
{id, set:{field: value}} rows, or a dict with items/rows/data.
"""
import argparse, csv, json, sys

CONTENT = ["stem","ask","options","answer","explanation","option_notes","distractors","topic","page","source","chapter"]

def load_items(path):
    d = json.load(open(path))
    if isinstance(d, dict):
        for k in ("items","rows","data"):
            if isinstance(d.get(k), list):
                d = d[k]; break
        else:
            raise SystemExit(f"{path}: no item list found")
    return d

def norm_row(r):
    if not isinstance(r, dict): return None, None
    i = r.get("id") or r.get("item_id")
    if not i: return None, None
    if isinstance(r.get("set"), dict):
        return i, dict(r["set"])
    return i, {k: v for k, v in r.items() if k in CONTENT}

def flat(v):
    if isinstance(v, list):
        return " | ".join(str(x) for x in v)
    if isinstance(v, dict):
        return json.dumps(v, ensure_ascii=False, sort_keys=True)
    return "" if v is None else str(v)

def cut(s, n=160):
    s = s.replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--served", required=True)
    ap.add_argument("--delta", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--full-md", default="")
    ap.add_argument("--part", default="", help="name of the served part this dump was taken from")
    ap.add_argument("--live", action="store_true", help="fetch what the site serves now and compare")
    a = ap.parse_args()

    import hashlib, os, re, urllib.request
    served_items = [it for it in load_items(a.served) if isinstance(it, dict) and it.get("id")]
    served = {it["id"]: it for it in served_items}
    dump_sha = hashlib.sha256(open(a.served, "rb").read()).hexdigest()
    print(f"served dump: {os.path.basename(a.served)} sha256 {dump_sha[:16]} items {len(served_items)} part {a.part or '(unstated)'}")
    if a.live:
        base = "https://mtarekm.github.io/hematologyacademy/"
        try:
            meta = json.load(urllib.request.urlopen(base + "meta.json", timeout=60))
            ug = [x for x in meta["files"] if x["k"] == "c:ug-items"][0]["n"]
            html = urllib.request.urlopen(base, timeout=60).read().decode("utf-8", "replace")
            chunk = re.search(r'src="\./(step1-[^"]+\.js)"', html)
            chunk = chunk.group(1) if chunk else "?"
            print(f"site serves now: c:ug-items {ug}, step1 chunk {chunk}")
            if a.part and a.part not in (ug, chunk):
                print(f"  STALE BASELINE: this dump names {a.part}, the site serves {ug} / {chunk}")
        except Exception as e:
            print(f"  live check failed: {e}")
    rows = []
    counts = {"NEW": 0, "NO-OP": 0, "CHANGED": 0, "SKIPPED": 0}
    field_tally = {}
    for r in load_items(a.delta):
        i, f = norm_row(r)
        if not i:
            counts["SKIPPED"] += 1; continue
        s = served.get(i)
        if s is None:
            counts["NEW"] += 1
            rows.append({"id": i, "status": "NEW", "fields": ",".join(sorted(f)),
                         "served_now": "(absent from served)", "delta_writes": cut(flat(f.get("explanation") or f.get("stem")))})
            continue
        diff = [k for k in f if flat(s.get(k)) != flat(f[k])]
        if not diff:
            counts["NO-OP"] += 1
            rows.append({"id": i, "status": "NO-OP", "fields": "", "served_now": "", "delta_writes": ""})
            continue
        counts["CHANGED"] += 1
        for k in diff: field_tally[k] = field_tally.get(k, 0) + 1
        sv = "; ".join(f"{k}: {cut(flat(s.get(k)), 110)}" for k in diff)
        nv = "; ".join(f"{k}: {cut(flat(f[k]), 110)}" for k in diff)
        rows.append({"id": i, "status": "CHANGED", "fields": ",".join(diff), "served_now": sv, "delta_writes": nv})

    label = a.label or a.delta.split("/")[-1]
    print(f"{label}: ids={len(rows)} new={counts['NEW']} changed={counts['CHANGED']} no-op={counts['NO-OP']} skipped={counts['SKIPPED']}")
    if field_tally:
        print("  fields changed:", ", ".join(f"{k}={v}" for k, v in sorted(field_tally.items(), key=lambda x: -x[1])))
    if a.out:
        with open(a.out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["id","status","fields","served_now","delta_writes"])
            w.writeheader(); w.writerows(rows)
        print("  wrote", a.out)
    if a.full_md:
        with open(a.full_md, "w") as fh:
            fh.write(f"# Served versus branch census: {label}\n\n")
            fh.write(f"served: {a.served}\ndelta: {a.delta}\n\n")
            fh.write(f"ids={len(rows)} new={counts['NEW']} changed={counts['CHANGED']} no-op={counts['NO-OP']}\n\n")
            for r in rows:
                if r["status"] == "NO-OP": continue
                fh.write(f"## {r['id']} — {r['status']} ({r['fields']})\n\n")
                fh.write(f"served now: {r['served_now']}\n\ndelta writes: {r['delta_writes']}\n\n")
        print("  wrote", a.full_md)
    return 0

if __name__ == "__main__":
    sys.exit(main())
