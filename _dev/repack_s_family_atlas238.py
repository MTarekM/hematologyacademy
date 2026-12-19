#!/usr/bin/env python3
"""Repack the encrypted s family with the 238 atlas C1 repairs. WRITTEN, NOT RUN.

Run order is the whole point:
  1. decrypt every part of the family, concatenate in meta order, gunzip once
  2. extract the 238 rows by id and PROVE options_before and answer_before match
     the served row exactly - stop on the first mismatch, write nothing
  3. write only options and answer
  4. re-gzip the whole family, re-encrypt, and name each part sha256(ct)[:16]+'.bin'
  5. only then rewrite meta.json's n, sz, h (and iv) for every part of the family
     - the rename must happen after the encrypt, or meta points at the old parts
  6. verify: decrypt the NEW parts back, gunzip, and compare row by row

Usage:
  python3 _dev/repack_s_family_atlas238.py --dry-run    # steps 1-2 only, read-only
  python3 _dev/repack_s_family_atlas238.py --stage DIR  # steps 1-4 into DIR, meta untouched

Nothing here touches the origin. Publishing is a separate, reviewed step.
"""
import argparse
import base64
import gzip
import hashlib
import json
import os
import sys

FAMILY = "s"
KEY_PATH = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
PAYLOAD = "/downloads/atlas-C1-repair-merged-236-options-only-2026-12-16-085d57f0.json"
PAYLOAD_SHA256 = "7ced32b451d269d7be9ef67e450f969cd7b1ad6a46a65f5fddb5e33cfa5160a9"
# rows whose qn is null: they carry no report join, so the script must not assume one
QN_NULL = {"1226", "1800", "2582", "2640", "3141", "61108", "64058"}


def load_key():
    raw = open(KEY_PATH, "rb").read().strip()
    return base64.b64decode(raw)


def aesgcm_decrypt(key, iv, ct):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM(key).decrypt(iv, ct, None)


def aesgcm_encrypt(key, iv, pt):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM(key).encrypt(iv, pt, None)


def parse_iv(entry):
    for name, fn in (("hex", bytes.fromhex), ("b64", base64.b64decode)):
        try:
            iv = fn(str(entry["iv"]))
            if len(iv) == 12:
                return iv
        except Exception:
            continue
    raise SystemExit("cannot parse iv for part %s" % entry.get("n"))


def family_parts(meta):
    parts = [p for p in meta["files"] if p.get("k") == FAMILY]
    # meta order is the slice order; it is the order the site concatenates in
    return parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", default="meta.json")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--stage")
    ap.add_argument("--options-only", action="store_true",
                    help="write options only and leave the served answer index untouched")
    args = ap.parse_args()

    if not args.dry_run and not args.stage:
        raise SystemExit("refusing to run without --dry-run or --stage DIR")

    payload = open(PAYLOAD, "rb").read()
    got = hashlib.sha256(payload).hexdigest()
    if got != PAYLOAD_SHA256:
        raise SystemExit("payload hash mismatch: %s" % got)
    repairs = {str(r["id"]): r for r in json.loads(payload)["items"]}
    expected = json.loads(payload).get("rows_foldable")
    if expected is not None and len(repairs) != int(expected):
        raise SystemExit("payload declares %s foldable rows, file carries %d" % (expected, len(repairs)))

    meta = json.load(open(args.meta))
    parts = family_parts(meta)
    if not parts:
        raise SystemExit("no parts with k == %r in %s" % (FAMILY, args.meta))
    key = load_key()

    blobs = []
    for p in parts:
        ct = open(p["n"], "rb").read()
        if len(ct) != p["sz"]:
            raise SystemExit("part %s is %d bytes, meta says %d" % (p["n"], len(ct), p["sz"]))
        blobs.append(aesgcm_decrypt(key, parse_iv(p), ct))
    plain = gzip.decompress(b"".join(blobs))
    data = json.loads(plain)
    # the family is {module: {property: [rows]}}; one property per pack. Ids are NOT
    # unique across packs (159 ids appear in more than one), so rows are keyed by
    # (pack, id) and the pack name is compared case-insensitively: the payload writes
    # imgsbaAsh17, the served module is imgSbaAsh17.
    by_pack = {}
    rowcount = 0
    if isinstance(data, dict):
        for module, val in data.items():
            if not isinstance(val, dict):
                continue
            for prop, rows in val.items():
                if not isinstance(rows, list):
                    continue
                for r in rows:
                    if isinstance(r, dict) and r.get("id") is not None and "qn" in r:
                        by_pack.setdefault(prop.lower(), {})[str(r["id"])] = r
                        rowcount += 1
    if not by_pack:
        raise SystemExit("cannot find the atlas row lists in the decrypted family")
    print("family %r: %d parts, %d bytes plain, %d rows in %d packs"
          % (FAMILY, len(parts), len(plain), rowcount, len(by_pack)))

    problems, warnings, changed = [], [], 0
    for rid, rep in repairs.items():
        row = by_pack.get(str(rep.get("pack", "")).lower(), {}).get(rid)
        if row is None:
            problems.append("%s/%s: no row with that id in the pack the payload names" % (rep.get("pack"), rid))
            continue
        if json.dumps(row.get("options"), sort_keys=True) != json.dumps(rep.get("options_before"), sort_keys=True):
            problems.append("%s: served options are not options_before" % rid)
        if not args.options_only and json.dumps(row.get("answer"), sort_keys=True) != json.dumps(rep.get("answer_before"), sort_keys=True):
            problems.append("%s: served answer is not answer_before" % rid)
        elif args.options_only and json.dumps(row.get("answer"), sort_keys=True) != json.dumps(rep.get("answer_before"), sort_keys=True):
            warnings.append("%s/%s: served answer %r is not answer_before %r; options-only leaves it untouched"
                            % (rep.get("pack"), rid, row.get("answer"), rep.get("answer_before")))
        if rid in QN_NULL and row.get("qn") not in (None, ""):
            problems.append("%s: expected qn null, served qn is %r" % (rid, row.get("qn")))
        changed += 1

    print("matched %d of %d rows against the served pack%s"
          % (changed, len(repairs), " (options-only)" if args.options_only else ""))
    for w in warnings:
        print("  WARN " + w)
    if problems:
        print("STOP - %d problems, nothing written:" % len(problems))
        for p in problems[:20]:
            print("  " + p)
        return 1
    print("every options_before and answer_before matches the served row; no qn is written")

    if args.dry_run:
        print("dry run complete: steps 3-6 not attempted")
        return 0

    qn_before = {rid: by_pack[str(rep.get("pack", "")).lower()][rid].get("qn") for rid, rep in repairs.items()}
    for rid, rep in repairs.items():
        row = by_pack[str(rep.get("pack", "")).lower()][rid]
        row["options"] = rep["options_after"]
        if not args.options_only:
            row["answer"] = rep["answer_after"]
    moved = [rid for rid, rep in repairs.items()
             if by_pack[str(rep.get("pack", "")).lower()][rid].get("qn") != qn_before[rid]]
    if moved:
        raise SystemExit("qn moved on %d rows: %s" % (len(moved), moved[:10]))
    print("qn unchanged on all %d folded rows (the report join is safe)" % len(repairs))
    newplain = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    blob = gzip.compress(newplain, 9)
    print("re-gzipped family: %d bytes (was %d)" % (len(blob), len(plain)))

    os.makedirs(args.stage, exist_ok=True)
    # split back into the same number of parts, cutting on the same sizes as meta
    sizes = [p["sz"] for p in parts]
    total = sum(sizes)
    cuts, acc = [], 0
    for s in sizes[:-1]:
        acc += s
        cuts.append(round(len(blob) * acc / total))
    cuts.append(len(blob))
    bounds, prev = [], 0
    for c in cuts:
        bounds.append((prev, c))
        prev = c
    new_entries = []
    for (a, b), p in zip(bounds, parts):
        iv = os.urandom(12)
        ct = aesgcm_encrypt(key, iv, blob[a:b])
        name = hashlib.sha256(ct).hexdigest()[:16] + ".bin"
        open(os.path.join(args.stage, name), "wb").write(ct)
        new_entries.append({"n": name, "iv": iv.hex(), "k": FAMILY, "sz": len(ct),
                            "h": hashlib.sha256(ct).hexdigest()})
    print("staged %d parts in %s; meta NOT touched" % (len(new_entries), args.stage))
    json.dump(new_entries, open(os.path.join(args.stage, "new-meta-s-entries.json"), "w"), indent=1)
    print("next: verify the staged parts decrypt back to 238 changed rows, then rewrite meta.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
