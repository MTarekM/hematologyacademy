#!/usr/bin/env python3
"""Add whole chapters to the served c:ug-items part.

Appends new items to the part the site serves right now. Refuses unless: the
served plaintext re-serialises byte for byte, every existing item is untouched
and in the same order, no incoming id is already served, and every incoming item
is a complete Step 3 item (5 options, 0-based answer, all fields present).

Reports, before writing anything: id count before and after, the number of ids
that are new, and whether any existing item carries an n at all.

usage: ug_add.py --chapter FILE:NAME [--chapter FILE:NAME ...] [--build ID] [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, urllib.request, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = "https://mtarekm.github.io/hematologyacademy/"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
WT = "/tmp/w164"
REQUIRED = ["id", "stem", "ask", "options", "answer", "explanation", "topic", "source", "tag"]

def ser(items):
    return json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", action="append", required=True, help="FILE:CHAPTER_NAME")
    ap.add_argument("--build", default="ugx-2026-12-09z190")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    key = base64.b64decode(open(KEY).read().strip())
    meta_live = json.load(urllib.request.urlopen(BASE + "meta.json", timeout=60))
    ent = [x for x in meta_live["files"] if x["k"] == "c:ug-items"][0]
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
    with_n = sum(1 for it in items if "n" in it)
    print(f"existing items carrying an n: {with_n} of {len(items)}")

    served_ids = [it["id"] for it in items]
    known = set(served_ids)
    incoming = []
    for spec in a.chapter:
        path, name = spec.rsplit(":", 1)
        rows = json.load(open(path))
        print(f"{os.path.basename(path)}: {len(rows)} rows, chapter {name!r}")
        for r in rows:
            missing = [k for k in REQUIRED if not r.get(k) and r.get(k) != 0]
            assert not missing, f"{r.get('id')} missing {missing}"
            assert isinstance(r["answer"], int) and 0 <= r["answer"] <= 4, f"{r['id']} answer {r['answer']!r}"
            assert len(r["options"]) == 5, f"{r['id']} has {len(r['options'])} options"
            assert r["id"] not in known, f"{r['id']} is already served"
            assert not any(r["id"] == x["id"] for x in incoming), f"{r['id']} appears twice"
            it = dict(r)
            it["step"] = "3"
            it["chapter"] = name
            incoming.append(it)

    before = [json.loads(json.dumps(it)) for it in items]
    items.extend(incoming)
    newbody = ser(items)
    after = json.loads(newbody)
    print(f"items after {len(after)}; new ids {len(incoming)}")
    assert len(after) == len(before) + len(incoming), "count does not add up"
    assert [it["id"] for it in after[: len(before)]] == served_ids, "existing order changed"
    moved = 0
    for old, new in zip(before, after):
        for k in set(old) | set(new):
            if json.dumps(old.get(k), sort_keys=True) != json.dumps(new.get(k), sort_keys=True):
                moved += 1
                print(f"  EXISTING ITEM CHANGED: {old['id']} field {k}")
    assert moved == 0, f"{moved} fields moved on existing items"
    n_moves = sum(1 for old, new in zip(before, after) if old.get("n") != new.get("n"))
    print(f"existing ids whose n moved: {n_moves}")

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
        if x["k"] == "c:ug-items":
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
