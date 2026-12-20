#!/usr/bin/env python3
"""Cut a Step 1 chunk, or verify one, with the name taken from the WHOLE FILE hash.

Why this exists: on 16 Dec two folded chunks were named from sha256 of the JSON payload
only, omitting the "window.__UGDATA=" prefix, so the name was the hash of the rows and
not of the file (step1-bbfdcc1c27ad8caa.js hashes as a file to 15bdd70c...). Nothing was
served wrongly - the bytes at that URL never changed - but the label was a different
contract from every other chunk. The naming now lives here, and it asserts.

  python3 _dev/cut_step1_chunk.py --rows rows.json --out .
  python3 _dev/cut_step1_chunk.py --verify step1-<hash>.js
"""
import argparse
import hashlib
import json
import os
import sys

PREFIX = "window.__UGDATA="
# the two names cut by the old generator: payload hash, not file hash. Recorded, not renamed.
LEGACY = {
    "step1-7dbc7886db9b1eea.js": "55b70328d24d1d20",   # z786 micromol fold, payload-hash name
    "step1-bbfdcc1c27ad8caa.js": "15bdd70c0a79a763",   # z787 spelled sweep, payload-hash name
}


def name_for(body):
    return "step1-%s.js" % hashlib.sha256(body).hexdigest()[:16]


def write_chunk(rows, out_dir="."):
    payload = json.dumps(rows, separators=(",", ":"), ensure_ascii=False)
    body = (PREFIX + payload).encode()
    name = name_for(body)
    path = os.path.join(out_dir, name)
    with open(path, "wb") as fh:
        fh.write(body)
    # the assertion that would have caught the 16 Dec defect: the file on disk must hash
    # to the hex in its own name
    with open(path, "rb") as fh:
        got = hashlib.sha256(fh.read()).hexdigest()
    want = name[len("step1-"):-len(".js")]
    if not got.startswith(want):
        raise SystemExit("REFUSING: wrote %s but the file hashes to %s" % (name, got[:16]))
    print("wrote %s (%d B), name is its own file hash %s" % (name, len(body), got[:16]))
    return name


def verify(path):
    with open(path, "rb") as fh:
        got = hashlib.sha256(fh.read()).hexdigest()
    base = os.path.basename(path)
    want = base[len("step1-"):-len(".js")]
    if got.startswith(want):
        print("ok %s is its own file hash %s" % (base, got[:16]))
        return 0
    if base in LEGACY and got.startswith(LEGACY[base]):
        print("legacy %s: named from the payload hash, file hash is %s (recorded exception)" % (base, got[:16]))
        return 0
    print("FAIL %s: file hash is %s, name is not" % (base, got[:16]))
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows")
    ap.add_argument("--out", default=".")
    ap.add_argument("--verify")
    a = ap.parse_args()
    if a.verify:
        return verify(a.verify)
    if not a.rows:
        raise SystemExit("give --rows or --verify")
    rows = json.load(open(a.rows))
    if not isinstance(rows, list):
        rows = rows.get("rows") or rows.get("items")
    write_chunk(rows, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
