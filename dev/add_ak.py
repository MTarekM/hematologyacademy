#!/usr/bin/env python3
"""Add the stable review key (ak) to every served row of one content part.

The review record is keyed by Qt(item): the item's ak when it has one, otherwise jt(stem, ask),
a hash of the item's own text. Setting ak to the item id makes the key independent of the text, so a
stem or ask edit stops resetting a student's history.

usage: add_ak.py --key c:ug-items|c:mrcp-items [--write]
"""
import argparse, base64, gzip, hashlib, json, os, random, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = "https://mtarekm.github.io/hematologyacademy/"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
WT = "/tmp/hpush"


def get(url):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
    return urllib.request.urlopen(req, timeout=180).read()


def dumps(items):
    return json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    key = base64.b64decode(open(KEY).read().strip())
    meta = json.loads(get(BASE + "meta.json?cb=%d" % random.randrange(10 ** 9)))
    row = [x for x in meta["files"] if x["k"] == a.key][0]
    ct = get(BASE + row["n"] + "?cb=%d" % random.randrange(10 ** 9))
    raw = gzip.decompress(AESGCM(key).decrypt(base64.b64decode(row["iv"]), ct, None))
    items = json.loads(raw)
    print("served part    %s  %d items  %d bytes  sha256 %s" % (row["n"], len(items), len(ct), hashlib.sha256(ct).hexdigest()[:16]))
    if dumps(items) != raw:
        raise SystemExit("REFUSED round trip lossy")
    print("round trip     byte-identical")

    fails = []
    no_id = [x for x in items if not isinstance(x.get("id"), str) or not x["id"]]
    if no_id:
        fails.append("%d rows without a string id" % len(no_id))
    ids = [x.get("id") for x in items]
    if len(set(ids)) != len(ids):
        fails.append("%d duplicate ids" % (len(ids) - len(set(ids))))
    already = [x["id"] for x in items if "ak" in x]
    wrong = [x["id"] for x in items if "ak" in x and x["ak"] != x["id"]]
    print("rows already carrying ak: %d (of those, ak != id: %d)" % (len(already), len(wrong)))

    out = []
    for x in items:
        y = dict(x)
        y["ak"] = x["id"]
        out.append(y)

    # gates
    if [y["id"] for y in out] != ids:
        fails.append("id order changed")
    drift = [y["id"] for x, y in zip(items, out) if sorted(set(y) - set(x)) != ["ak"] or any(x[k] != y[k] for k in x)]
    if drift:
        fails.append("%d rows changed in a field other than ak: %s" % (len(drift), drift[:5]))
    if any(y["ak"] != y["id"] for y in out):
        fails.append("ak != id on some row")
    print("gate: rows %d, ids unchanged, every row differs only by ak, ak == id: %s" % (len(out), not fails))

    body = dumps(out)
    gz = gzip.compress(body, 6, mtime=0)
    iv = os.urandom(12)
    ctout = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ctout).hexdigest()[:16] + ".bin"
    back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ctout, None)))
    ok_back = sum(1 for y in back if y.get("ak") == y.get("id"))
    print("built part     %s  %d bytes (%+d)  rows back %d, ak==id on %d" % (
        name, len(ctout), len(ctout) - len(ct), len(back), ok_back))
    if len(back) != len(out) or ok_back != len(out):
        fails.append("read-back mismatch")
    print("VERDICT        %s" % ("PASS" if not fails else "REFUSED: " + "; ".join(fails)))
    if fails:
        return 1
    if not a.write:
        print("dry run        nothing written")
        return 0

    open(os.path.join(WT, name), "wb").write(ctout)
    meta_path = os.path.join(WT, "meta.json")
    repo = json.loads(open(meta_path, "rb").read())
    live_other = [x for x in meta["files"] if x["k"] != a.key]
    repo_other = [x for x in repo["files"] if x["k"] != a.key]
    if repo_other != live_other:
        print("note           served meta.json differs from the worktree in another part; using the served entries")
    files = [({"n": name, "iv": base64.b64encode(iv).decode(), "k": a.key,
               "sz": len(ctout), "h": hashlib.sha256(ctout).hexdigest()} if x["k"] == a.key else x)
             for x in meta["files"]]
    open(meta_path, "w").write(json.dumps({"v": meta.get("v", 3), "files": files}, separators=(",", ":")))
    print("written        %s and meta.json (not pushed)" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
