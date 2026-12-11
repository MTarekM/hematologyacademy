#!/usr/bin/env python3
"""Rebuild an MRCP item in the served shape, and prove a scratch pack carries every field.

Derived from the served side on 9 December 2026 (dev/mrcp-transform-faithfulness-2026-12-09.md).
Nine of the sixteen served fields are mechanical or constant; the rest copy with two
renames. The six fields main ruled on are carried: evidence, status and reviewer through,
and key -> answer, options -> option texts, branch -> system renamed.

Nothing here writes a served part. --scratch builds a part, decrypts it back and reports
what survived, so a field can be proven before it is ever offered to the site.

usage: mrcp_transform.py --payload FILE [--scratch] [--limit N]
       mrcp_transform.py --blocks GLOB [--scratch]
"""
import argparse, base64, glob, gzip, hashlib, json, os, sys

KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"

SYS = {
    "Endocrinology, diabetes and metabolic medicine": "Endocrinology",
    "Clinical pharmacology and therapeutics": "Clinical pharmacology",
    "Gastroenterology and hepatology": "Gastroenterology",
}

SERVED_FIELDS = ["ak", "answer", "ask", "chapter", "difficulty", "evidence", "explanation", "id",
                 "member", "options", "origin", "part", "reviewer", "source", "status", "stem",
                 "step", "style", "system", "topic"]

def texts(x):
    o = x.get("option_texts") or x.get("options") or []
    if o and isinstance(o[0], dict):
        return [q.get("text") for q in o]
    return list(o)

def from_payload(x):
    """A writer payload item (option_texts + rationale + review) to the served shape."""
    return {
        "id": x["id"], "stem": x["stem"], "ask": x["ask"],
        "options": texts(x), "answer": x["answer"],
        "explanation": x.get("rationale") or x.get("explanation"),
        "source": x.get("source"), "step": "MRCP",
        "system": SYS.get(x.get("system"), x.get("system")),
        "part": int(x.get("part")), "style": "academy", "chapter": "academy",
        "member": "mrcp", "origin": x.get("origin"),
        "topic": x.get("topic"), "difficulty": x.get("difficulty"),
        "evidence": x.get("evidence"),
        "status": x.get("review"),
        "reviewer": x.get("reviewer"),
        "ak": x.get("ak"),
    }

def from_block(x):
    """A writer chapter block item (options[{label,text}], key letter) to the served shape."""
    opts = x["options"]
    t = [o["text"] for o in opts]
    idx = None
    for n, o in enumerate(opts):
        if o.get("label") == x.get("key"):
            idx = n
    if idx is None and isinstance(x.get("key"), int):
        idx = x["key"]
    return {
        "id": x["id"], "stem": x["stem"], "ask": x["ask"],
        "options": t, "answer": idx,
        "explanation": x.get("rationale"), "source": x.get("source"),
        "step": "MRCP", "system": SYS.get(x.get("branch"), x.get("branch")),
        "part": 1, "style": "academy", "chapter": "academy", "member": "mrcp",
        "origin": "original", "topic": None, "difficulty": None,
        "evidence": x.get("evidence"), "status": x.get("status"),
        "reviewer": x.get("reviewer"), "ak": x.get("ak"),
    }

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

def load_json(path):
    return json.load(open(path))

def scratch_pack(items, key):
    """Build a part the way the served one is built, then read it back."""
    body = json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode()
    gz = gzip.compress(body, 6, mtime=0)
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ct).hexdigest()[:16] + ".bin"
    back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ct, None)))
    return name, ct, iv, back

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload")
    ap.add_argument("--blocks")
    ap.add_argument("--scratch", action="store_true")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    if not a.payload and not a.blocks:
        print("need --payload or --blocks"); return 2
    if a.payload:
        raw = items_of(load_json(a.payload)); build = from_payload; label = "payload"
    else:
        raw = []
        for f in sorted(glob.glob(a.blocks)):
            raw += items_of(load_json(f))
        build = from_block; label = "blocks"
    if a.limit:
        raw = raw[:a.limit]
    items = [build(x) for x in raw]
    print("=== transform %s: %d items ===" % (label, len(items)))
    # coverage: which fields are populated, and on how many items
    cov = {}
    for it in items:
        for f in SERVED_FIELDS:
            if it.get(f) is not None:
                cov[f] = cov.get(f, 0) + 1
    print("field coverage (items carrying a non-null value):")
    for f in SERVED_FIELDS:
        print("  %-12s %d / %d" % (f, cov.get(f, 0), len(items)))
    keys = set()
    for it in items:
        keys |= set(it)
    print("distinct fields in the output: %d -> %s" % (len(keys), ", ".join(sorted(keys))))
    extra = keys - set(SERVED_FIELDS)
    if extra:
        print("FIELDS NOT IN THE SERVED SCHEMA: %s" % ", ".join(sorted(extra)))
    if a.scratch:
        key = base64.b64decode(open(KEY).read().strip())
        name, ct, iv, back = scratch_pack(items, key)
        print("\n=== scratch pack ===")
        print("  part        %s  %d bytes" % (name, len(ct)))
        print("  items out   %d (in %d), ids and order preserved: %s"
              % (len(back), len(items), [x["id"] for x in back] == [x["id"] for x in items]))
        surv = {f: sum(1 for x in back if x.get(f) is not None) for f in SERVED_FIELDS}
        print("  fields surviving the round trip, non-null:")
        for f in SERVED_FIELDS:
            print("    %-12s %d / %d" % (f, surv[f], len(back)))
        same = all(json.dumps({k: v for k, v in y.items()}, sort_keys=True) ==
                   json.dumps({k: v for k, v in x.items()}, sort_keys=True)
                   for x, y in zip(items, back))
        print("  every field value identical after the round trip: %s" % same)
        ev = [x for x in back if x.get("evidence")]
        if ev:
            print("  one item carrying evidence through: %s, %d located statement(s), first url %s"
                  % (ev[0]["id"], len(ev[0]["evidence"]), (ev[0]["evidence"][0] or {}).get("url")))
        out = "/tmp/mrcp-scratch-%s" % name
        open(out, "wb").write(ct)
        json.dump({"k": "c:mrcp-items", "n": name, "sz": len(ct),
                   "iv": base64.b64encode(iv).decode(),
                   "h": hashlib.sha256(ct).hexdigest()}, open(out + ".meta.json", "w"), indent=1)
        print("  written     %s and %s.meta.json (scratch only, nothing served)" % (out, out))
    return 0

if __name__ == "__main__":
    sys.exit(main())
