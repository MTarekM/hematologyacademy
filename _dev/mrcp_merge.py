#!/usr/bin/env python3
"""Merge a writer patch into the served MRCP part, with the checks run before and after.

Prove the patch was built against the served state, prove the merge touched only the
fields it names, build the part, then read the built part back and confirm the merged
fields are in it. A merge reported from the write side alone is not a merge.

usage: mrcp_merge.py --patch FILE [--patch FILE] [--write]
"""
import argparse, base64, gzip, hashlib, json, os, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

B = "https://mtarekm.github.io/hematologyacademy/"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
KEYNAME = "c:mrcp-items"

def get(p):
    with urllib.request.urlopen(urllib.request.Request(B + p, headers={"Cache-Control": "no-cache"}), timeout=300) as r:
        return r.read()

def fetch_served(key):
    meta = json.loads(get("meta.json"))
    ent = [x for x in meta["files"] if x["k"] == KEYNAME][0]
    raw = get(ent["n"])
    items = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(ent["iv"]), raw, None)))
    return meta, ent, items, hashlib.sha256(raw).hexdigest()

def items_of(obj):
    out = []
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("id"), str):
                out.append(o)
            else:
                for v in o.values():
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(obj)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--patch", action="append", required=True)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--retirements", help="a retirement record: the served ids this build removes on purpose. A dropped id is otherwise a truncation, so the expected set is named here rather than the guard being silenced")
    ap.add_argument("--self-test", action="store_true",
                    help="also build a part with the merged evidence stripped, the defect this gate exists for, and show the gate refusing it")
    a = ap.parse_args()
    key = base64.b64decode(open(KEY).read().strip())
    meta, ent, served, served_sha = fetch_served(key)
    by_id = {x["id"]: x for x in served}
    print("served part %s, %d items, sha256 %s" % (ent["n"], len(served), served_sha[:16]))

    ops = []
    for f in a.patch:
        d = json.load(open(f))
        its = d["items"] if isinstance(d, dict) and "items" in d else items_of(d)
        print("patch %-42s %2d items, sha256 %s" % (os.path.basename(f), len(its), hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]))
        for it in its:
            ops.append((it.get("kind") or "repair_at_id", it))

    print("\nGATE A  key_before_text against the served correct option")
    a_ok = a_bad = a_new = 0
    for kind, it in ops:
        s = by_id.get(it["id"])
        if s is None:
            a_new += 1; continue
        if it.get("key_before_text") == s["options"][s["answer"]]:
            a_ok += 1
        else:
            a_bad += 1
            print("  %-18s MISMATCH served %r vs key_before_text %r" % (it["id"], s["options"][s["answer"]][:50], str(it.get("key_before_text"))[:50]))
    print("  match %d, mismatch %d, not served %d, of %d" % (a_ok, a_bad, a_new, len(ops)))

    print("\nGATE B  every field the patch changes exists on the served item")
    b_bad = 0
    for kind, it in ops:
        s = by_id.get(it["id"])
        if s is None: continue
        for f in (it.get("changes") or {}):
            if f not in s:
                b_bad += 1; print("  %-18s changes %s, absent from the served item" % (it["id"], f))
    print("  unknown fields: %d" % b_bad)

    out = list(served)
    by_out = {x["id"]: x for x in out}
    touched = {}
    added = []
    for kind, it in ops:
        ch = dict(it.get("changes") or {})
        if it.get("source"): ch["source"] = it["source"]
        if it.get("evidence") is not None: ch["evidence"] = it["evidence"]
        s = by_out.get(it["id"])
        if s is None:
            new = {"id": it["id"], "chapter": "academy", "member": "mrcp", "step": "MRCP",
                   "part": 1, "style": "academy", "origin": "original",
                   "system": it.get("system") or "Endocrinology", "topic": None, "difficulty": None}
            new.update(ch)
            out.append(new); by_out[new["id"]] = new; touched[new["id"]] = sorted(ch); added.append(new["id"])
            continue
        for k, v in ch.items():
            s[k] = v
        touched[s["id"]] = sorted(ch)

    retired, retired_absent = [], []
    if a.retirements:
        rd = json.load(open(a.retirements))
        wanted = [r["id"] if isinstance(r, dict) else r for r in rd["retirements"]]
        for i in wanted:
            if i in by_out:
                retired.append(i)
            else:
                retired_absent.append(i)
        out = [x for x in out if x["id"] not in retired]
        for i in retired: by_out.pop(i, None)
        print("\nRETIREMENTS  %s: %d named, %d present in the served set"
              % (os.path.basename(a.retirements), len(wanted), len(retired)))
        if retired_absent:
            print("  named but not served, so nothing to remove: %s" % ", ".join(retired_absent))

    print("\nGATE C  the built item set against the served set")
    missing = [x['id'] for x in served if x['id'] not in by_out]
    unexpected = [i for i in missing if i not in retired]
    print("  in %d, out %d, added %d, missing %d (expected %d, unexpected %d)"
          % (len(served), len(out), len(added), len(missing), len(retired), len(unexpected)))
    print("  ids removed on purpose: %s" % (", ".join(retired) if retired else "none"))
    print("  ids added: %s" % (", ".join(added) if added else "none"))
    if unexpected:
        print("  UNEXPECTED MISSING IDS, a truncation: %s" % ", ".join(unexpected))
    drift = []
    for x in served:
        if x["id"] in retired: continue
        y = by_out.get(x["id"])
        if y is None: continue   # an id that vanished unannounced is GATE C's refusal, not a crash here
        for k in x:
            if k in touched.get(x["id"], []): continue
            if x[k] != y.get(k): drift.append((x["id"], k))
    print("  fields changed outside the patch's own list: %d %s" % (len(drift), drift[:5]))

    body = json.dumps(out, separators=(",", ":"), ensure_ascii=False).encode()
    gz = gzip.compress(body, 6, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ct).hexdigest()[:16] + ".bin"
    back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ct, None)))
    print("\nGATE D  the built part, decrypted back")
    print("  part %s, %d bytes, %d in, %d out, order preserved %s"
          % (name, len(ct), len(out), len(back), [x["id"] for x in back] == [x["id"] for x in out]))
    present = 0
    for kind, it in ops:
        y = [x for x in back if x["id"] == it["id"]]
        if not y:
            print("  %-18s MISSING from the built part" % it["id"]); continue
        y = y[0]
        ok = all(y.get(k) == v for k, v in (it.get("changes") or {}).items())
        ok = ok and (it.get("evidence") is None or y.get("evidence") == it["evidence"])
        ok = ok and (not it.get("source") or y.get("source") == it["source"])
        if ok: present += 1
        else: print("  %-18s merged fields not present as given" % it["id"])
    still_there = [i for i in retired if any(x["id"] == i for x in back)]
    print("  retired ids absent from the built part: %d of %d %s"
          % (len(retired) - len(still_there), len(retired), ("STILL PRESENT: " + ", ".join(still_there)) if still_there else ""))
    print("  merged items whose changed fields are present in the built part: %d of %d" % (present, len(ops)))
    print("  items carrying evidence in the built part: %d of %d" % (sum(1 for x in back if x.get("evidence")), len(back)))

    if a.self_test:
        print("\nSELF TEST  the same build with evidence stripped, as the old transform would leave it")
        stripped = []
        for x in out:
            y = dict(x); y.pop("evidence", None); stripped.append(y)
        gz2 = gzip.compress(json.dumps(stripped, separators=(",", ":"), ensure_ascii=False).encode(), 6, mtime=0)
        iv2 = os.urandom(12)
        ct2 = AESGCM(key).encrypt(iv2, gz2, None)
        back2 = json.loads(gzip.decompress(AESGCM(key).decrypt(iv2, ct2, None)))
        caught = 0
        for kind, it in ops:
            y = [x for x in back2 if x["id"] == it["id"]][0]
            if it.get("evidence") is not None and y.get("evidence") != it["evidence"]:
                caught += 1
        print("  items whose merged evidence the read-back finds missing: %d of %d" % (caught, len(ops)))
        print("  the gate would %s this build" % ("REFUSE" if caught else "PASS"))

    ok = (a_bad == 0 and b_bad == 0 and not drift and not unexpected and not retired_absent
          and not still_there and present == len(ops))
    print("\nVERDICT %s" % ("PASS" if ok else "REFUSED"))
    if not ok:
        print("nothing written"); return 1
    if a.write:
        open(os.path.join("/tmp/hpush", name), "wb").write(ct)
        # replace the row in place, keep the file's own shape: compact, no trailing newline,
        # rows in their original order. A reformatted meta.json is a 900-line diff around a one-row change.
        row = {"n": name, "iv": base64.b64encode(iv).decode(), "k": KEYNAME,
               "sz": len(ct), "h": hashlib.sha256(ct).hexdigest()}
        files = []
        for x in meta["files"]:
            files.append(row if x["k"] == KEYNAME else x)
        if not any(x["k"] == KEYNAME for x in meta["files"]):
            files.append(row)
        open("/tmp/hpush/meta.json", "w").write(json.dumps({"v": meta.get("v", 3), "files": files}, separators=(",", ":")))
        print("written %s and meta.json (not pushed)" % name)
    else:
        print("dry run: nothing written")
    return 0

if __name__ == "__main__":
    sys.exit(main())
