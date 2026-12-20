#!/usr/bin/env python3
"""Citation gate: no item cites the MSD Manual. MSD is excluded by standing rule (main, 2026-12-10).

The rule was only ever applied as a licence strip (dev/ug_strip.py drops the evidence text for MSD,
First Aid and JAMA citations) which leaves the item and its MSD citation in `source`, `source_page`
and `source_url` on the served surface. This gate refuses the item instead.

  check  <file> [...]   refuse a payload or packed chunk carrying an MSD-cited item
  filter <in> <out>     drop MSD-cited items from a payload before the merge sees them
  report <file>         counts by chapter, for measuring what is already served
"""
import json, os, re, sys, collections

MSD = re.compile(r"msd ?manual|msdmanuals", re.I)
# Every field except the rendered prose. A citation is not only `source`: the page-store
# provenance fields (`page`, `page_carries_quote`, `page_sha256`, `source_url`) name the page the
# item was read against, and 91 of the 127 served MSD items name it in `page_carries_quote`.
PROSE = {"stem", "ask", "explanation", "options", "option_notes", "distractors", "topic", "tag",
         "drug_coverage", "notes", "why"}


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


def cites_msd(x):
    for k, v in x.items():
        if k in PROSE:
            continue
        if MSD.search(str(v if not isinstance(v, (dict, list)) else json.dumps(v, ensure_ascii=False))):
            return True
    return False


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    mode = argv[1]
    if mode == "check":
        bad = 0
        for p in argv[2:]:
            rows = [x for x in rows_from(p) if isinstance(x, dict)]
            hits = [x.get("id") for x in rows if cites_msd(x)]
            print("%-58s items %5d  MSD-cited %d %s" % (os.path.basename(p)[:58], len(rows), len(hits), "" if not hits else hits[:12]))
            bad += len(hits)
        print("REFUSED" if bad else "clean", "-", bad, "MSD-cited items")
        return 1 if bad else 0
    if mode == "filter":
        rows = rows_from(argv[2])
        dropped = [x.get("id") for x in rows if isinstance(x, dict) and cites_msd(x)]
        kept = [x for x in rows if not (isinstance(x, dict) and cites_msd(x))]
        json.dump(kept, open(argv[3], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print("kept %d, dropped %d MSD-cited: %s" % (len(kept), len(dropped), dropped))
        return 1 if dropped else 0
    if mode == "report":
        rows = [x for x in rows_from(argv[2]) if isinstance(x, dict)]
        hits = [x for x in rows if cites_msd(x)]
        by = collections.Counter(x.get("chapter") or x.get("ch") or "?" for x in hits)
        pre = collections.Counter(str(x.get("id", "")).rsplit("-", 1)[0] for x in hits)
        print("items %d, MSD-cited %d" % (len(rows), len(hits)))
        for k, v in by.most_common():
            print("  %-42s %d" % (k[:42], v))
        print("  by id prefix:", dict(pre))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
