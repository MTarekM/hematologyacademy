#!/usr/bin/env python3
"""Licence and build-note strip over the served c:ug-items part (Step 2 CK + Step 3).

Base is the part the site serves right now, decrypted, never a merged file. Refuses to write unless:
  * the served plaintext re-serialises byte for byte from the parse, and matches its meta hash
  * the same ids stay in the same order, and the item count does not move
  * only the fields this strip names move, each on the number of ids it is meant to move on
  * after the strip: zero fact_source, zero quoted fragments in `source`, zero Objective notes, zero
    per cent / mould, zero source_file; evidence only where the citation is StatPearls
  * note_coherence stays clean on the result

What it does, per item:
  1. fact_source removed                                    -> sidecar
  2. "Objective: <sentence>" removed from every text field   -> sidecar
  3. per cent -> percent, mould -> mold (stem, distractors, options, option_notes, explanation)
  4. quoted fragments in `source` reduced to title + page   -> sidecar
  5. evidence removed where the citation is First Aid or the MSD Manual (licence, ruled 2026-12-09)
  6. source_file removed everywhere (dead path in the payload)

usage: ug_strip.py [--write] [--build ID]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, urllib.request, collections
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import note_coherence
import strip_served as S
import check_source_file_paths as CSF

BASE = "https://mtarekm.github.io/hematologyacademy/"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
WT = "/tmp/hpush"
SIDECAR_DIR = "/tmp/strip"
BUILD = "ugx-2026-12-09z201"

TEXT_FIELDS = ("stem", "ask", "explanation", "distractors", "topic", "evidence")
LIST_FIELDS = ("options", "option_notes")
PROSE = ("stem", "ask", "explanation", "distractors", "topic")   # spelling conversion only, never evidence/fact_source/source/page
COMMERCIAL = ("first aid", "msdmanuals", "msd manual", "jama")   # JAMA added on main's ruling 2026-12-09 (S3-06-034)
CITE_FIELDS = ("source", "source_book", "source_url", "source_file", "source_page")


def ser(items):
    return json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode()


def cite(x):
    return " ".join(str(x.get(k) or "") for k in CITE_FIELDS)


def is_commercial(x):
    """Cited to a commercial book and to nothing open. An item citing both First Aid and a StatPearls
    page keeps its evidence: the evidence text is the StatPearls text (214 of those match the NBK page
    verbatim), and the StatPearls licence question is still open."""
    s = cite(x).lower()
    if re.search(r"nbk\d+", s):
        return False
    return any(c in s for c in COMMERCIAL)


def gates(items, tag, orig=None):
    """Citation class is read from the original item: the strip removes source_file, which is one of the
    fields that says where the text came from, so classifying the result by itself would relabel items."""
    c = collections.Counter()
    per = collections.Counter()
    for x in items:
        st = x["id"].split("-")[0]
        per[st] += 1
        if x.get("fact_source"): c["fact_source"] += 1
        if S.QUOTE.search(str(x.get("source", ""))): c["source_quote"] += 1
        if "source_file" in x: c["source_file_key"] += 1
        if x.get("evidence"):
            c["evidence"] += 1
            if is_commercial((orig or {}).get(x["id"], x)): c["evidence_commercial"] += 1
            else: c["evidence_open"] += 1
        texts = [x.get(f) for f in TEXT_FIELDS] + [o for f in LIST_FIELDS for o in (x.get(f) or [])]
        if any(isinstance(t, str) and "Objective:" in t for t in texts): c["objective_note"] += 1
        prose = [x.get(f) for f in PROSE] + [o for f in LIST_FIELDS for o in (x.get(f) or [])]
        if any(isinstance(t, str) and re.search(r"\bper cent\b|\bmould\b|\bPer cent\b|\bMould\b", t) for t in prose):
            c["spelling"] += 1
    print("%-6s items %d %s | fact_source %d | quote in source %d | source_file key %d | evidence %d "
          "(commercial-cited %d, open-cited %d) | Objective note %d | per cent/mould %d" % (
              tag, len(items), dict(sorted(per.items())), c["fact_source"], c["source_quote"],
              c["source_file_key"], c["evidence"], c["evidence_commercial"], c["evidence_open"],
              c["objective_note"], c["spelling"]))
    return c


def strip_item(x, side):
    y = dict(x)
    st = y["id"].split("-")[0]
    commercial = is_commercial(x)          # read the citation before any field is removed
    touched = set()
    row = {"id": y["id"], "step": st}

    if y.get("fact_source"):
        row["fact_source"] = y.pop("fact_source"); touched.add("fact_source")
    if "source_file" in y:
        y.pop("source_file"); touched.add("source_file")
    if y.get("evidence") and commercial:
        row["evidence"] = y.pop("evidence"); touched.add("evidence")
        row["cited"] = {k: y.get(k) for k in ("source", "source_book", "source_url", "source_page") if y.get(k)}

    src = str(y.get("source", ""))
    if S.QUOTE.search(src):
        r, q = S.reduce_source(src)
        if r and r != src:
            row["source_full"] = src; row["source_quotes"] = q
            y["source"] = r; touched.add("source")

    notes = []
    for f in TEXT_FIELDS:
        v = y.get(f)
        if isinstance(v, str) and "Objective:" in v:
            t, n = S.strip_note(v)
            if n and t:
                y[f] = t; notes.extend(n); touched.add(f)
    for f in LIST_FIELDS:
        v = y.get(f)
        if isinstance(v, list) and any(isinstance(o, str) and "Objective:" in o for o in v):
            out = []
            for o in v:
                if isinstance(o, str) and "Objective:" in o:
                    t, n = S.strip_note(o)
                    if n and t: o = t; notes.extend(n); touched.add(f)
                out.append(o)
            y[f] = out

    for f in PROSE:
        if isinstance(y.get(f), str) and S.spell(y[f]) != y[f]:
            y[f] = S.spell(y[f]); touched.add(f)
    for f in LIST_FIELDS:
        if isinstance(y.get(f), list) and any(isinstance(o, str) and S.spell(o) != o for o in y[f]):
            y[f] = [S.spell(o) if isinstance(o, str) else o for o in y[f]]; touched.add(f)

    if notes:
        row["notes"] = notes
    if len(row) > 2:
        side[y["id"]] = row
    return y, touched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--build", default=BUILD)
    a = ap.parse_args()

    key = base64.b64decode(open(KEY).read().strip())
    meta_live = json.load(urllib.request.urlopen(BASE + "meta.json", timeout=60))
    ent = [x for x in meta_live["files"] if x["k"] == "c:ug-items"][0]
    raw = urllib.request.urlopen(BASE + ent["n"], timeout=180).read()
    h = hashlib.sha256(raw).hexdigest()
    print("served part    %s  %d bytes  sha256 %s" % (ent["n"], len(raw), h))
    assert h == ent["h"], "served part does not match its meta hash"
    pt = AESGCM(key).decrypt(base64.b64decode(ent["iv"]), raw, None)
    assert pt[:2] == b"\x1f\x8b", "plaintext is not gzip"
    body = gzip.decompress(pt)
    items = json.loads(body)
    assert ser(items) == body, "re-serialisation does not reproduce the served plaintext"
    print("items          %d; served plaintext reproduced byte for byte from the parse" % len(items))

    before = gates(items, "BEFORE")
    ids_before = [x["id"] for x in items]
    side = {}
    new = []
    expected = collections.Counter()
    for x in items:
        y, touched = strip_item(x, side)
        for f in touched:
            expected[f] += 1
        new.append(y)
    after = gates(new, "AFTER", {x["id"]: x for x in items})

    # what actually moved, and on how many ids
    diffs = collections.Counter()
    kept_evidence_moved = []
    for y, old in zip(new, items):
        for k in set(y) | set(old):
            if (k in y) != (k in old) or json.dumps(y.get(k), sort_keys=True) != json.dumps(old.get(k), sort_keys=True):
                diffs[k] += 1
                if k == "evidence" and not is_commercial(old): kept_evidence_moved.append(y["id"])
    print("field diffs    %s" % dict(sorted(diffs.items())))
    print("expected       %s" % dict(sorted(expected.items())))

    fails = []
    if [x["id"] for x in new] != ids_before: fails.append("ids or order changed")
    if len(new) != len(items): fails.append("item count changed")
    if dict(diffs) != dict(expected): fails.append("fields moved %s, strip expected %s" % (dict(sorted(diffs.items())), dict(sorted(expected.items()))))
    for k in ("fact_source", "source_quote", "objective_note", "spelling", "source_file_key"):
        if after[k]: fails.append("%s survives on %d items" % (k, after[k]))
    if kept_evidence_moved: fails.append("evidence moved on %d open-cited items" % len(kept_evidence_moved))
    if after["evidence"] != before["evidence"] - before["evidence_commercial"]:
        fails.append("evidence kept %d, expected %d" % (after["evidence"], before["evidence"] - before["evidence_commercial"]))
    empt = [x["id"] for x in new if not str(x.get("explanation", "")).strip()]
    print("empty explanation after strip: %d" % len(empt))
    if empt: fails.append("empty explanation on %d items: %s" % (len(empt), empt[:5]))
    # no field may lose text other than the note / quote / key removals: length only ever falls on those
    grown = [x["id"] for x, o in zip(new, items) if len(str(x.get("explanation", ""))) > len(str(o.get("explanation", "")))]
    print("explanations that grew: %d" % len(grown))
    if grown: fails.append("explanation grew on %d items: %s" % (len(grown), grown[:5]))
    # the dead-path gate, on the result
    tmp = os.path.join(SIDECAR_DIR, "ug_after.json")
    json.dump(new, open(tmp, "w"), ensure_ascii=False)
    bad, n_items, n_key, n_missing = CSF.check(tmp, forbid=True)
    if bad: fails.append("check_source_file_paths fails on the result")

    note_coherence.assert_clean(new, "the ug strip")

    gz = gzip.compress(ser(new), 6, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ct).hexdigest()[:16] + ".bin"
    print("new part       %s  %d bytes (%+d)  sha256 %s" % (name, len(ct), len(ct) - len(raw), hashlib.sha256(ct).hexdigest()[:16] + "..."))
    print("sidecar rows   %d (fact_source %d, evidence %d, notes %d, source_full %d)" % (
        len(side), sum("fact_source" in v for v in side.values()), sum("evidence" in v for v in side.values()),
        sum("notes" in v for v in side.values()), sum("source_full" in v for v in side.values())))
    print("GATE           %s" % ("PASS" if not fails else "FAIL: " + "; ".join(fails)))
    if fails:
        return 1
    if not a.write:
        print("dry run        nothing written")
        return 0

    open(os.path.join(WT, name), "wb").write(ct)
    meta_path = os.path.join(WT, "meta.json")
    meta_repo = json.loads(open(meta_path, "rb").read())
    if meta_repo != meta_live:
        # Pages lag: the served meta can still be the previous build's. The base is what is served, so the
        # live meta wins, and the only entry this build changes is c:ug-items. Anything else differing is a
        # real divergence and refuses.
        live_other = [x for x in meta_live["files"] if x["k"] != "c:ug-items"]
        repo_other = [x for x in meta_repo["files"] if x["k"] != "c:ug-items"]
        print("meta           served meta.json differs from the worktree (Pages lag); every other part entry is identical: %s" % (live_other == repo_other))
        assert live_other == repo_other, "served meta.json differs from the worktree in a part this build does not touch"
        meta_repo = meta_live
    for x in meta_repo["files"]:
        if x["k"] == "c:ug-items":
            x["n"], x["sz"], x["h"], x["iv"] = name, len(ct), hashlib.sha256(ct).hexdigest(), base64.b64encode(iv).decode()
    open(meta_path, "wb").write(json.dumps(meta_repo, separators=(",", ":")).encode())
    os.makedirs(SIDECAR_DIR, exist_ok=True)
    side_path = os.path.join(SIDECAR_DIR, "ug_sidecar-%s.json" % a.build)
    json.dump(side, open(side_path, "w"), ensure_ascii=False, indent=0)
    print("written        %s, meta.json; sidecar %s (%d bytes)" % (name, side_path, os.path.getsize(side_path)))
    print("stamp          run deploy.py --build %s to stamp build.json, index.html ha-build and version.json" % a.build)
    return 0


if __name__ == "__main__":
    sys.exit(main())
