#!/usr/bin/env python3
"""Fold the MRCP Part 2 lane's 653-row A set into the served c:mrcp-items bank, in served form.

Add-or-replace by id. A row already served is replaced whole, so before replacing anything this
prints, per id, every field the served row carries that the incoming row does not - a replace that
omits a field deletes it, and that is how the 9 Dec Step 3 notes went.

The payload was never cut from the served blob and its own gate ran in union mode, so this applies
the served-form checks itself: the served plaintext must re-serialise byte for byte, the required
field set is derived from the served bank rather than assumed, note coherence is run, and the built
part is decrypted back and read.

usage: fold_mrcp2_653_2026-12-12.py --payload FILE [--added DATE] [--write]
"""
import argparse, base64, collections, gzip, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import note_coherence
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = "/downloads/z299"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
KEYNAME = "c:mrcp-items"
OUT = "/tmp/hpush"
CONF = {"step": "MRCP", "style": "academy", "chapter": "academy", "member": "mrcp"}
SYS_MAP = {
    "Endocrinology, diabetes and metabolic medicine": "Endocrinology",
    "Clinical pharmacology and therapeutics": "Clinical pharmacology",
    "Gastroenterology and hepatology": "Gastroenterology",
}


def ser(rows):
    return json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode()


def dedupe_key(r):
    return (r.get("stem") or "")[:160] + "|" + (r.get("ask") or "")[:60]


def load():
    meta = json.load(open(os.path.join(ROOT, "meta.json")))
    ent = [x for x in meta["files"] if x["k"] == KEYNAME][0]
    raw = open(os.path.join(ROOT, ent["n"]), "rb").read()
    key = base64.b64decode(open(KEY).read().strip())
    pt = AESGCM(key).decrypt(base64.b64decode(ent["iv"]), raw, None)
    return meta, ent, raw, pt, key, json.loads(gzip.decompress(pt))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--added", default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    meta, ent, raw, pt, key, served = load()
    print("served part %s, %d rows, %d bytes, sha256 %s" % (ent["n"], len(served), len(raw), hashlib.sha256(raw).hexdigest()[:16]))

    print("\nGATE 1  the served plaintext re-serialises byte for byte")
    plain = gzip.decompress(pt)
    print("  plaintext %d bytes, re-serialised %d bytes, identical %s" % (len(plain), len(ser(served)), ser(served) == plain))
    if ser(served) != plain:
        print("VERDICT REFUSED"); return 1

    inc = json.load(open(a.payload))
    if isinstance(inc, dict):
        inc = inc.get("rows") or inc.get("items")
    print("\nincoming %s: %d rows" % (os.path.basename(a.payload), len(inc)))

    print("\nGATE 2  the payload's own field sets (claimed uniform on every row)")
    ks = collections.Counter(tuple(sorted(r.keys())) for r in inc)
    print("  key sets: %d" % len(ks))
    for s, n in ks.most_common():
        print("    %4d rows, %d fields: %s" % (n, len(s), ",".join(s)))
    union = set(k for r in inc for k in r)
    print("  fields present on some rows and not others: %s"
          % {k: sum(1 for r in inc if k in r) for k in sorted(union) if sum(1 for r in inc if k in r) != len(inc)})

    print("\nGATE 3  conformance (step/style/chapter/member), then the 653 on one field set")
    out = []
    for r in inc:
        row = dict(r)
        row["system"] = SYS_MAP.get(row.get("system"), row.get("system"))
        row["part"] = int(row["part"])
        for k, v in CONF.items():
            row[k] = v
        if a.added:
            row["added"] = a.added
        out.append(row)
    ks2 = collections.Counter(tuple(sorted(r.keys())) for r in out)
    print("  after conformance: %d key sets" % len(ks2))
    for s, n in ks2.most_common():
        print("    %4d rows, %d fields: %s" % (n, len(s), ",".join(s)))

    print("\nGATE 4  ids")
    ids = [r["id"] for r in out]
    dup = [i for i, n in collections.Counter(ids).items() if n > 1]
    served_by = {x["id"]: x for x in served}
    replace = [r for r in out if r["id"] in served_by]
    add = [r for r in out if r["id"] not in served_by]
    print("  %d rows, %d unique ids, %d duplicated in the payload" % (len(ids), len(set(ids)), len(dup)))
    print("  already served (replace): %d    new (append): %d" % (len(replace), len(add)))

    print("\nGATE 5  field loss on every replaced id (a replace takes the row whole)")
    loss = []
    for r in replace:
        s = served_by[r["id"]]
        gone = sorted(k for k in s if k not in r)
        if gone:
            loss.append((r["id"], gone))
    print("  replaced ids whose served row carries a field the payload does not: %d of %d" % (len(loss), len(replace)))
    for i, gone in loss[:20]:
        print("    %-20s would lose %s" % (i, gone))

    print("\nGATE 6  what actually changes on the served rows")
    changed = []
    for r in replace:
        s = served_by[r["id"]]
        diff = sorted(k for k in r if k in s and r[k] != s[k])
        if diff:
            changed.append((r["id"], diff))
    print("  replaced ids identical to what is served: %d of %d" % (len(replace) - len(changed), len(replace)))
    for i, diff in changed:
        print("    %-20s changes %s" % (i, diff))
        for k in diff:
            sv, nv = served_by[i][k], [r for r in replace if r["id"] == i][0][k]
            if isinstance(sv, list):
                print("        %s: %d -> %d options" % (k, len(sv), len(nv)))
                for n, (x, y) in enumerate(zip(sv, nv)):
                    if x != y:
                        print("          [%d] %r -> %r" % (n, x[:60], y[:60]))
            else:
                print("        %s: %r -> %r" % (k, str(sv)[:70], str(nv)[:70]))

    print("\nGATE 7  completeness in served form (required set derived from the served bank)")
    fields = collections.Counter(k for x in served for k in x)
    required = sorted(k for k, n in fields.items() if n / len(served) >= 0.95)
    print("  required on the served side (%d fields, on >=95%% of %d rows): %s" % (len(required), len(served), ", ".join(required)))
    bad = []
    for r in out:
        why = []
        for f in required:
            if r.get(f) in (None, "", []):
                why.append("no " + f)
        o = r.get("options") or []
        if len(o) != 5:
            why.append("%d options" % len(o))
        if not isinstance(r.get("answer"), int) or not (0 <= r.get("answer", -1) < max(1, len(o))):
            why.append("answer %r" % (r.get("answer"),))
        if any((not isinstance(t, str)) or not t.strip() for t in o):
            why.append("empty option text")
        if why:
            bad.append((r.get("id"), "; ".join(why)))
    print("  complete %d, failing %d, of %d" % (len(out) - len(bad), len(bad), len(out)))
    for i, w in bad[:20]:
        print("    %-20s %s" % (i, w))

    print("\nGATE 8  note coherence (the served instrument)")
    note_coherence.assert_clean(out, "payload")
    coh = note_coherence.failures(out)
    for i, w in coh[:10]:
        print("    %-20s %s" % (i, w))

    print("\nGATE 9  stem dedupe")
    keys = {}
    clash = []
    incoming_ids = set(ids)
    for x in served:
        if x["id"] in incoming_ids:
            continue
        keys.setdefault(dedupe_key(x), x["id"])
    for r in out:
        k = dedupe_key(r)
        if k in keys:
            clash.append((r["id"], keys[k]))
        elif k in [dedupe_key(z) for z in []]:
            pass
        else:
            keys[k] = r["id"]
    print("  %d incoming keys, %d clash with a served item that is not itself being replaced" % (len(out), len(clash)))
    for i, other in clash[:10]:
        print("    %-20s duplicates %s" % (i, other))

    print("\nGATE 10  key spread per system")
    flagged = 0
    for s in sorted(set(r["system"] for r in out)):
        rows = [r for r in out if r["system"] == s]
        c = collections.Counter(r["answer"] for r in rows)
        n = len(rows)
        top = max(c.values())
        mark = ""
        if n >= 20 and top / n >= 0.40:
            flagged += 1
            mark = "  <-- FLAG %d%% on one letter" % round(100 * top / n)
        print("  %-42s %3d rows  %s%s" % (s, n, [c.get(i, 0) for i in range(5)], mark))
    print("  systems flagged (n>=20): %d of %d" % (flagged, len(set(r["system"] for r in out))))

    blocking = bad or dup or loss or clash or coh
    if blocking:
        print("\nVERDICT REFUSED: %d complete-failures, %d duplicates, %d field-loss, %d stem clashes, %d note failures. Nothing built."
              % (len(bad), len(dup), len(loss), len(clash), len(coh)))
        return 1

    print("\nBUILD  add-or-replace by id, served order kept, new ids appended")
    out_rows = []
    by_in = {r["id"]: r for r in out}
    for x in served:
        out_rows.append(by_in.get(x["id"], x))
    added_ids = [r["id"] for r in out if r["id"] not in served_by]
    out_rows.extend(r for r in out if r["id"] not in served_by)
    body = ser(out_rows)
    gz = gzip.compress(body, 6, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ct).hexdigest()[:16] + ".bin"
    back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ct, None)))
    p1 = sum(1 for x in back if x.get("part") == 1)
    p2 = sum(1 for x in back if x.get("part") == 2)
    acad2 = sum(1 for x in back if x.get("part") == 2 and x.get("style") == "academy")
    print("  rows in %d, out %d (replaced %d, appended %d)" % (len(served), len(back), len(replace), len(added_ids)))
    print("  part 1 %d, part 2 %d, of which academy %d, imported %d" % (p1, p2, acad2, p2 - acad2))
    print("  served order preserved for the served rows: %s" % ([x["id"] for x in back[:len(served)]] == [x["id"] for x in served]))
    print("  every payload row present: %d of %d" % (sum(1 for r in out if any(x["id"] == r["id"] for x in back)), len(out)))
    print("  part file %s, %d bytes (os.path.getsize), sha256 %s" % (name, len(ct), hashlib.sha256(ct).hexdigest()[:16]))
    for r in replace:
        y = [x for x in back if x["id"] == r["id"]][0]
        same = all(y.get(k) == r[k] for k in r)
        print("  read-back %-20s all payload fields present as given: %s" % (y["id"], same))
    if not a.write:
        print("\ndry run: nothing written")
        return 0
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, name), "wb").write(ct)
    print("  written %s, getsize %d" % (os.path.join(OUT, name), os.path.getsize(os.path.join(OUT, name))))
    row = {"n": name, "iv": base64.b64encode(iv).decode(), "k": KEYNAME, "sz": len(ct), "h": hashlib.sha256(ct).hexdigest()}
    files = [row if x["k"] == KEYNAME else x for x in meta["files"]]
    open(os.path.join(OUT, "meta.json"), "w").write(json.dumps({"v": meta.get("v", 3), "files": files}, separators=(",", ":")))
    print("  written %s/meta.json" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
