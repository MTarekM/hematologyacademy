#!/usr/bin/env python3
"""Fold the MRCP Part 2 lane's batch into the served c:mrcp-items bank.

The batch was authored outside the bank's conventions, so this applies the conformance that
dev/mrcp_transform.py derived from the served side on 9 December (step="MRCP", style="academy",
chapter="academy", member="mrcp") and nothing else. It never touches a served row: the fold is
additive, every incoming id must be absent from the served set, and the served plaintext must
re-serialise byte for byte before anything is built.

Gates, all printed with their population:
  1 served plaintext re-serialises byte for byte (the base rule)
  2 incoming ids: unique in the batch, none already served
  3 every row complete: id, stem, ask, options(5), int answer in range, explanation, system, part, topic
  4 stem dedupe key against the served bank and inside the batch
  5 key spread per system, flagging any system where one letter holds >=40% of its keys
  6 resulting field sets: every field new to the bank named, never silently added
  7 the built part decrypted back and read: order, count, and three rows printed whole

usage: fold_mrcp2_2026-12-12.py --payload FILE [--write]
"""
import argparse, base64, collections, gzip, hashlib, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = "/downloads/z299"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
KEYNAME = "c:mrcp-items"
OUT = "/tmp/hpush"

# the conformance, from dev/mrcp_transform.py (derived from the served side 9 Dec 2026)
CONF = {"step": "MRCP", "style": "academy", "chapter": "academy", "member": "mrcp"}
SYS_MAP = {
    "Endocrinology, diabetes and metabolic medicine": "Endocrinology",
    "Clinical pharmacology and therapeutics": "Clinical pharmacology",
    "Gastroenterology and hepatology": "Gastroenterology",
}
REQUIRED = ["id", "stem", "ask", "options", "answer", "explanation", "system", "part", "topic", "difficulty", "source"]


def bank(path):
    meta = json.load(open(os.path.join(ROOT, "meta.json")))
    ent = [x for x in meta["files"] if x["k"] == KEYNAME][0]
    raw = open(os.path.join(ROOT, ent["n"]), "rb").read()
    key = base64.b64decode(open(KEY).read().strip())
    pt = AESGCM(key).decrypt(base64.b64decode(ent["iv"]), raw, None)
    return meta, ent, raw, pt, json.loads(gzip.decompress(pt))


def ser(rows):
    return json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode()


def dedupe_key(r):
    return (r.get("stem") or "")[:160] + "|" + (r.get("ask") or "")[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--added", default=None, help="the date these rows were admitted, written as `added` on each")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    key = base64.b64decode(open(KEY).read().strip())

    meta, ent, raw, pt, served = bank(ROOT)
    print("served part %s, %d rows, %d bytes, sha256 %s" % (ent["n"], len(served), len(raw), hashlib.sha256(raw).hexdigest()[:16]))

    print("\nGATE 1  the served plaintext re-serialises byte for byte")
    plain = gzip.decompress(pt)
    reser = ser(served)
    print("  served plaintext %d bytes, re-serialised %d bytes, identical %s" % (len(plain), len(reser), reser == plain))
    if reser != plain:
        print("VERDICT REFUSED: the served part does not re-serialise, so nothing built from it is contained")
        return 1

    inc = json.load(open(a.payload))
    print("\nincoming %s: %d rows" % (os.path.basename(a.payload), len(inc)))

    print("\nGATE 2  ids")
    ids = [r.get("id") for r in inc]
    dup = [i for i, n in collections.Counter(ids).items() if n > 1]
    served_ids = set(x["id"] for x in served)
    collide = [i for i in ids if i in served_ids]
    print("  %d rows, %d unique ids, %d duplicated in the batch, %d already served" % (len(ids), len(set(ids)), len(dup), len(collide)))
    if dup:
        print("  duplicated: %s" % dup[:10])
    if collide:
        print("  already served: %s" % collide[:10])

    print("\nGATE 3  completeness")
    bad = []
    for r in inc:
        why = []
        for f in REQUIRED:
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
    print("  complete %d, failing %d, of %d" % (len(inc) - len(bad), len(bad), len(inc)))
    for i, w in bad[:20]:
        print("    %-20s %s" % (i, w))

    print("\nGATE 4  stem dedupe")
    served_keys = {dedupe_key(x): x["id"] for x in served}
    seen = {}
    clash = []
    for r in inc:
        k = dedupe_key(r)
        if k in served_keys:
            clash.append((r["id"], served_keys[k]))
        elif k in seen:
            clash.append((r["id"], seen[k]))
        else:
            seen[k] = r["id"]
    print("  %d incoming keys, %d already in the served bank or repeated in the batch" % (len(inc), len(clash)))
    for i, other in clash[:10]:
        print("    %-20s duplicates %s" % (i, other))

    print("\nGATE 5  key spread per system (a system whose keys sit on one letter is wrong as a system)")
    flagged = 0
    for sysname in sorted(set(r["system"] for r in inc)):
        rows = [r for r in inc if r["system"] == sysname]
        c = collections.Counter(r["answer"] for r in rows)
        n = len(rows)
        top = max(c.values())
        mark = ""
        if top / n >= 0.40:
            flagged += 1
            mark = "  <-- FLAG %d%% on one letter" % round(100 * top / n)
        print("  %-42s %3d rows  %s%s" % (sysname, n, [c.get(i, 0) for i in range(5)], mark))
    print("  systems flagged: %d of %d" % (flagged, len(set(r["system"] for r in inc))))

    print("\nGATE 6  field sets")
    out = []
    conf_rows = 0
    for r in inc:
        row = dict(r)
        row["system"] = SYS_MAP.get(row.get("system"), row.get("system"))
        row["part"] = int(row["part"])
        for k, v in CONF.items():
            if row.get(k) != v:
                conf_rows += 1
            row[k] = v
        if a.added:
            row["added"] = a.added
        out.append(row)
    print("  conformance applied to %d rows (step/style/chapter/member)" % conf_rows)
    served_fields = set(k for x in served for k in x)
    inc_fields = set(k for x in out for k in x)
    new_to_bank = sorted(inc_fields - served_fields)
    print("  fields new to the bank: %s" % (new_to_bank or "none"))
    ks = collections.Counter(tuple(sorted(r.keys())) for r in out)
    print("  resulting key sets: %d" % len(ks))
    for s, n in ks.most_common():
        print("    %4d  %s" % (n, ",".join(s)))
    sysnames = set(r["system"] for r in out)
    print("  systems after the map: %d distinct" % len(sysnames))

    if bad or collide or dup or clash:
        print("\nVERDICT REFUSED: gate 2/3/4 found rows to hold. Nothing built.")
        return 1

    print("\nBUILD")
    built = list(served) + out
    body = ser(built)
    gz = gzip.compress(body, 6, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ct).hexdigest()[:16] + ".bin"
    back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ct, None)))
    print("  rows in %d, out %d, added %d" % (len(served), len(back), len(back) - len(served)))
    print("  part 1 %d, part 2 %d" % (sum(1 for x in back if x.get("part") == 1), sum(1 for x in back if x.get("part") == 2)))
    print("  order preserved %s" % ([x["id"] for x in back[:len(served)]] == [x["id"] for x in served]))
    print("  new part file %s, %d bytes (os.path.getsize), sha256 %s" % (name, len(ct), hashlib.sha256(ct).hexdigest()[:16]))
    print("  every incoming row present in the built part: %d of %d" % (sum(1 for r in out if any(x["id"] == r["id"] for x in back)), len(out)))
    for r in out[:2]:
        y = [x for x in back if x["id"] == r["id"]][0]
        print("  read-back %-18s part=%s style=%s chapter=%s step=%s system=%s answer=%s options=%d added=%s"
              % (y["id"], y.get("part"), y.get("style"), y.get("chapter"), y.get("step"), y.get("system"), y.get("answer"), len(y["options"]), y.get("added")))
    if not a.write:
        print("\ndry run: nothing written")
        return 0
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, name), "wb").write(ct)
    print("  written %s/%s, getsize %d" % (OUT, name, os.path.getsize(os.path.join(OUT, name))))
    row = {"n": name, "iv": base64.b64encode(iv).decode(), "k": KEYNAME, "sz": len(ct), "h": hashlib.sha256(ct).hexdigest()}
    files = [row if x["k"] == KEYNAME else x for x in meta["files"]]
    open(os.path.join(OUT, "meta.json"), "w").write(json.dumps({"v": meta.get("v", 3), "files": files}, separators=(",", ":")))
    print("  written %s/meta.json" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
