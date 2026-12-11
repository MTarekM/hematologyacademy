#!/usr/bin/env python3
"""Remove the "Objective: ..." build note from the served c:ug-items part (Step 2 CK + Step 3).

One class only, tonight: the objective note. The licence and spelling passes in ug_strip.py are
their own windows and are not run here, so a failure here cannot be blamed on them.

Same strip as the Step 1 packer: strip_served.OBJ, anchored at a sentence start, repeated until
none remain, the note removed rather than the field truncated, and what now opens the field
capitalised when the note was the opening sentence.

Base is the part the site serves right now, decrypted. Refuses to write unless:
  * the served plaintext re-serialises byte for byte from the parse and matches its meta hash
  * the same ids stay in the same order and the item count does not move
  * only the text fields move, and only on ids that carried a note
  * after the strip: zero objective notes on every text field, per surface, printed whether zero or not
  * no explanation is emptied and no field grows

usage: ug_strip_objective.py [--write] [--build ID]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, urllib.request, collections
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strip_served as S

BASE = "https://mtarekm.github.io/hematologyacademy/"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = "z213"

TEXT_FIELDS = ("stem", "ask", "explanation", "distractors", "topic", "evidence")
LIST_FIELDS = ("options", "option_notes")


def ser(items):
    return json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode()


def notes_in(x):
    n = 0
    for f in TEXT_FIELDS:
        v = x.get(f)
        if isinstance(v, str):
            n += len(S.OBJ.findall(v))
    for f in LIST_FIELDS:
        for o in (x.get(f) or []):
            if isinstance(o, str):
                n += len(S.OBJ.findall(o))
    return n


def surface(x):
    return str(x.get("step") or x.get("part") or "?")


def census(items, tag):
    per = collections.Counter()
    hit = collections.Counter()
    for x in items:
        st = surface(x)
        per[st] += 1
        if notes_in(x):
            hit[st] += 1
    print("%-6s objective-note items %s | of %s | items %d"
          % (tag, dict(sorted(hit.items())) or 0, dict(sorted(per.items())), len(items)))
    return hit, per


def strip_item(x):
    y = dict(x)
    touched = []
    for f in TEXT_FIELDS:
        v = y.get(f)
        if isinstance(v, str) and S.OBJ.search(v):
            new, notes = S.strip_note(v)
            if notes:
                y[f] = new
                touched.append(f)
    for f in LIST_FIELDS:
        vals = y.get(f)
        if isinstance(vals, list):
            out = []
            changed = False
            for o in vals:
                if isinstance(o, str) and S.OBJ.search(o):
                    new, notes = S.strip_note(o)
                    if notes:
                        out.append(new)
                        changed = True
                        continue
                out.append(o)
            if changed:
                y[f] = out
                touched.append(f)
    return y, touched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--build", default=BUILD)
    a = ap.parse_args()

    key = base64.b64decode(open(KEY).read().strip())
    meta_live = json.load(urllib.request.urlopen(BASE + "meta.json", timeout=60))
    ent = [x for x in meta_live["files"] if x["k"] == "c:ug-items"][0]
    old_name = ent["n"]
    raw = urllib.request.urlopen(BASE + old_name, timeout=180).read()
    h = hashlib.sha256(raw).hexdigest()
    print("served part    %s  %d bytes  sha256 %s" % (old_name, len(raw), h))
    assert h == ent["h"], "served part does not match its meta hash"
    pt = AESGCM(key).decrypt(base64.b64decode(ent["iv"]), raw, None)
    assert pt[:2] == b"\x1f\x8b", "plaintext is not gzip"
    body = gzip.decompress(pt)
    items = json.loads(body)
    assert ser(items) == body, "re-serialisation does not reproduce the served plaintext"
    print("items          %d; served plaintext reproduced byte for byte from the parse" % len(items))

    before_hit, before_per = census(items, "BEFORE")
    ids_before = [x["id"] for x in items]

    new = []
    expected = collections.Counter()
    carriers = set()
    for x in items:
        y, touched = strip_item(x)
        for f in touched:
            expected[f] += 1
        if touched:
            carriers.add(x["id"])
        new.append(y)

    after_hit, after_per = census(new, "AFTER")

    diffs = collections.Counter()
    for y, old in zip(new, items):
        for k in set(y) | set(old):
            if json.dumps(y.get(k), sort_keys=True) != json.dumps(old.get(k), sort_keys=True):
                diffs[k] += 1
    print("field diffs    %s" % dict(sorted(diffs.items())))
    print("ids carrying a note before: %d; ids whose text moved: %d" % (sum(before_hit.values()), len(carriers)))

    fails = []
    if [x["id"] for x in new] != ids_before:
        fails.append("ids or order changed")
    if len(new) != len(items):
        fails.append("item count changed")
    if dict(diffs) != dict(expected):
        fails.append("fields moved %s, strip expected %s" % (dict(sorted(diffs.items())), dict(sorted(expected.items()))))
    extra = set(diffs) - set(TEXT_FIELDS) - set(LIST_FIELDS)
    if extra:
        fails.append("a field outside the text fields moved: %s" % sorted(extra))
    if sum(after_hit.values()):
        fails.append("objective note survives on %d items: %s" % (sum(after_hit.values()), dict(after_hit)))
    empt = [x["id"] for x in new if not str(x.get("explanation", "")).strip()]
    if empt:
        fails.append("empty explanation on %d items: %s" % (len(empt), empt[:5]))
    grown = [x["id"] for x, o in zip(new, items) if len(str(x.get("explanation", ""))) > len(str(o.get("explanation", "")))]
    if grown:
        fails.append("explanation grew on %d items: %s" % (len(grown), grown[:5]))
    if len(carriers) != sum(before_hit.values()):
        fails.append("carriers %d vs note items %d" % (len(carriers), sum(before_hit.values())))

    gz = gzip.compress(ser(new), 6, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ct).hexdigest()[:16] + ".bin"
    print("new part       %s  %d bytes (%+d)  sha256 %s" % (name, len(ct), len(ct) - len(raw), hashlib.sha256(ct).hexdigest()))
    print("GATE           %s" % ("PASS" if not fails else "FAIL: " + "; ".join(fails)))
    if fails:
        return 1
    if not a.write:
        print("dry run        nothing written")
        return 0

    open(os.path.join(ROOT, name), "wb").write(ct)
    meta_path = os.path.join(ROOT, "meta.json")
    meta_repo = json.loads(open(meta_path, "rb").read())
    if meta_repo != meta_live:
        live_other = [x for x in meta_live["files"] if x["k"] != "c:ug-items"]
        repo_other = [x for x in meta_repo["files"] if x["k"] != "c:ug-items"]
        print("meta           served meta.json differs from the worktree; every other part entry identical: %s"
              % (live_other == repo_other))
        assert live_other == repo_other, "served meta.json differs in a part this build does not touch"
        meta_repo = meta_live
    for x in meta_repo["files"]:
        if x["k"] == "c:ug-items":
            x["n"], x["sz"], x["h"], x["iv"] = name, len(ct), hashlib.sha256(ct).hexdigest(), base64.b64encode(iv).decode()
    open(meta_path, "wb").write(json.dumps(meta_repo, separators=(",", ":")).encode())

    # keep the part that was just replaced, so a page already loaded can still fetch it
    pk_path = os.path.join(ROOT, ".packkeep.json")
    keep = json.loads(open(pk_path).read()) if os.path.exists(pk_path) else {}
    lst = keep.setdefault("c:ug-items", [])
    if old_name not in lst:
        lst.append(old_name)
    open(pk_path, "w").write(json.dumps(keep, separators=(",", ":")))

    print("written        %s, meta.json, .packkeep.json keeps %s" % (name, old_name))
    print("stamp          run deploy.py --build %s" % a.build)
    return 0


if __name__ == "__main__":
    sys.exit(main())
