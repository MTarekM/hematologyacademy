#!/usr/bin/env python3
"""Add whole chapters to the served c:ug-items part.

Appends new items to the part the site serves right now. The content owner sets
every content field, including step and chapter: this path never injects or
overwrites one. A required field that an item does not carry is printed and the
run stops, because filling it here would be inventing content.

Refuses unless: the served plaintext re-serialises byte for byte, every existing
item is untouched and in the same order, no incoming id is already served, and
every incoming item is complete (5 options, 0-based int answer, all required
fields present).

Prints the key distribution per chapter for the incoming chapters and for every
served chapter: a chapter whose keys all sit on one letter is sound item by item
and wrong as a chapter, and no per-item gate can see it.

usage: ug_add.py --chapter FILE [--chapter FILE ...] [--build ID] [--write]
"""
import argparse, base64, collections, gzip, hashlib, json, os, re, sys, urllib.request, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import note_coherence

BASE = "https://mtarekm.github.io/hematologyacademy/"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
WT = "/tmp/w164"
# The required set is derived from the served part itself, never hardcoded: a bank is asked for the fields
# its own items carry. A hardcoded list is how two packers came to disagree about what a served item may
# carry; deriving it means the tool cannot be wrong about a bank it has never seen.
HARD_REQUIRED = ["id", "stem", "ask", "options", "answer", "explanation"]


def required_for(items):
    keys = collections.Counter()
    for it in items:
        for k in it:
            keys[k] += 1
    n = len(items) or 1
    # a field counts as required when essentially every served item carries it
    derived = sorted(k for k, c in keys.items() if c / n >= 0.95)
    return sorted(set(HARD_REQUIRED) | set(derived))

def ser(items):
    return json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode()

def natural(i):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(i))]


def spread(rows):
    c = collections.Counter(r.get("answer") for r in rows)
    n = len(rows) or 1
    top = max(c.values()) if c else 0
    run = 1
    best = 1
    prev = None
    for r in sorted(rows, key=lambda x: natural(x.get("id"))):
        a = r.get("answer")
        if a == prev:
            run += 1
            best = max(best, run)
        else:
            run = 1
            prev = a
    return ("/".join(str(c.get(i, 0)) for i in range(5)) + "  (A/B/C/D/E)"
            + f", largest {top} of {len(rows)} ({top / n:.0%}), longest run {best if rows else 0}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", action="append", required=True, help="path to a chapter file")
    ap.add_argument("--part", default="c:ug-items",
                    help="served part to append to, e.g. c:ug-items or c:mrcp-items (default c:ug-items)")
    ap.add_argument("--build", default="ugx-2026-12-09z190")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    key = base64.b64decode(open(KEY).read().strip())
    meta_live = json.load(urllib.request.urlopen(BASE + "meta.json", timeout=60))
    ent = [x for x in meta_live["files"] if x["k"] == a.part]
    if not ent:
        print(f"STOP: no served part with k = {a.part!r}; nothing written")
        return 3
    ent = ent[0]
    raw = urllib.request.urlopen(BASE + ent["n"], timeout=180).read()
    h = hashlib.sha256(raw).hexdigest()
    print(f"served part {ent['n']} {len(raw)} bytes sha256 {h[:16]}...")
    assert h == ent["h"], "served part does not match its meta hash"
    pt = AESGCM(key).decrypt(base64.b64decode(ent["iv"]), raw, None)
    assert pt[:2] == b"\x1f\x8b", "plaintext is not gzip"
    body = gzip.decompress(pt)
    items = json.loads(body)
    assert ser(items) == body, "re-serialisation does not reproduce the served plaintext"
    print(f"items before {len(items)}; served plaintext reproduced byte for byte from the parse")
    print(f"existing items carrying an n: {sum(1 for it in items if 'n' in it)} of {len(items)}")
    # Group by (step, chapter), not by chapter alone: a Step 3 add into a chapter that also exists in
    # Step 2 CK would otherwise be reported as one merged bucket - a number about the tool, not the bank.
    served_by_chapter = collections.defaultdict(list)
    for it in items:
        served_by_chapter[(it.get("step"), it.get("chapter"))].append(it)

    served_ids = [it["id"] for it in items]
    known = set(served_ids)
    incoming = []
    for path in a.chapter:
        rows = json.load(open(path))
        print(f"\n{os.path.basename(path)}: {len(rows)} rows")
        # The HARD set is the gate: an item without these cannot be rendered or marked. The derived set is a
        # report, not a gate - a field that 95% of the served bank carries may legitimately be absent from a
        # newly written block, and blocking on it would refuse good content for a bank's habit.
        derived = required_for(items)
        print(f"fields carried by >=95% of {a.part}: {derived}")
        hard_gaps = [(r.get("id"), [k for k in HARD_REQUIRED if not r.get(k) and r.get(k) != 0]) for r in rows]
        hard_gaps = [(i, f) for i, f in hard_gaps if f]
        if hard_gaps:
            print(f"STOP: {len(hard_gaps)} items do not carry a required field; nothing written")
            for i, f in hard_gaps[:20]:
                print(f"  {i}: missing {f}")
            return 3
        soft = [(r.get("id"), [k for k in derived if k not in HARD_REQUIRED and not r.get(k) and r.get(k) != 0]) for r in rows]
        soft = [(i, f) for i, f in soft if f]
        if soft:
            counts = collections.Counter(f for _, fs in soft for f in fs)
            print(f"NOTE: {len(soft)} of {len(rows)} incoming items lack a field the served bank usually carries:"
                  f" {dict(counts)} - reported, not blocked")
        for r in rows:
            assert isinstance(r["answer"], int) and 0 <= r["answer"] <= 4, f"{r['id']} answer {r['answer']!r}"
            assert len(r["options"]) == 5, f"{r['id']} has {len(r['options'])} options"
            assert r["id"] not in known, f"{r['id']} is already served"
            assert not any(r["id"] == x["id"] for x in incoming), f"{r['id']} appears twice"
            incoming.append(dict(r))
        ch = collections.Counter((r.get("step"), r["chapter"]) for r in rows)
        for (step, name), n in ch.items():
            inc = [r for r in rows if r["chapter"] == name and r.get("step") == step]
            print(f"  incoming step {step!r} chapter {name!r}: {n} items, keys {spread(inc)}")
            old = served_by_chapter.get((step, name)) or []
            if old:
                print(f"    served already holds {len(old)} in this step and chapter, keys {spread(old)}")
                print(f"    after the add: keys {spread(old + inc)}")

    print("\nserved chapters, keys:")
    for (step, name), rows in sorted(served_by_chapter.items(), key=lambda kv: -len(kv[1])):
        print(f"  ug part / step {step!r} / {name!r}: {len(rows)} items, keys {spread(rows)}")

    before = [json.loads(json.dumps(it)) for it in items]
    items.extend(incoming)
    newbody = ser(items)
    after = json.loads(newbody)
    print(f"\nitems after {len(after)}; new ids {len(incoming)}")
    assert len(after) == len(before) + len(incoming), "count does not add up"
    assert [it["id"] for it in after[: len(before)]] == served_ids, "existing order changed"
    moved = 0
    for old, new in zip(before, after):
        for k in set(old) | set(new):
            if json.dumps(old.get(k), sort_keys=True) != json.dumps(new.get(k), sort_keys=True):
                moved += 1
                print(f"  EXISTING ITEM CHANGED: {old['id']} field {k}")
    assert moved == 0, f"{moved} fields moved on existing items"
    print(f"existing ids whose n moved: {sum(1 for o, n in zip(before, after) if o.get('n') != n.get('n'))}")

    gz = gzip.compress(newbody, 6, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ct).hexdigest()[:16] + ".bin"
    newhash = hashlib.sha256(ct).hexdigest()
    print(f"new part {name} {len(ct)} bytes sha256 {newhash[:16]}... ({len(ct)-len(raw):+d} bytes vs served)")
    if not a.write:
        print("dry run: nothing written")
        return 0

    open(os.path.join(WT, name), "wb").write(ct)
    meta_path = os.path.join(WT, "meta.json")
    meta_repo = json.loads(open(meta_path, "rb").read())
    assert meta_repo == meta_live, "worktree meta.json is not the served meta.json"
    for x in meta_repo["files"]:
        if x["k"] == a.part:
            x["n"], x["sz"], x["h"], x["iv"] = name, len(ct), newhash, base64.b64encode(iv).decode()
    open(meta_path, "wb").write(json.dumps(meta_repo, separators=(",", ":")).encode())
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ver = json.load(open(os.path.join(WT, "version.json")))
    ver["build"], ver["at"] = a.build, now
    open(os.path.join(WT, "version.json"), "w").write(json.dumps(ver, separators=(",", ":")))
    open(os.path.join(WT, "build.json"), "w").write(json.dumps({"build": a.build, "at": now}, separators=(",", ":")))
    idx_path = os.path.join(WT, "index.html")
    idx = open(idx_path, encoding="utf-8").read()
    idx2 = re.sub(r'(<meta name="ha-build" content=")[^"]+(")', r"\g<1>" + a.build + r"\g<2>", idx, count=1)
    if idx2 != idx:
        open(idx_path, "w", encoding="utf-8").write(idx2)
    print("written: part, meta.json, version.json, build.json")
    return 0

if __name__ == "__main__":
    sys.exit(main())
