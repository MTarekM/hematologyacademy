#!/usr/bin/env python3
"""Apply an id-based delta to the served c:ug-items part.

Generalised from the z186 build.

Rebuilds c:ug-items from the part the site serves right now, changing the
explanation field on twelve ids and nothing else. Refuses to write unless the
census holds: the served plaintext re-serialises byte for byte, the same ids stay
in the same order, twelve explanations change, and no other field moves.

usage: ug_delta.py --delta FILE --build ugx-YYYY-MM-DDzNNN [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, urllib.request, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import note_coherence

BASE = "https://mtarekm.github.io/hematologyacademy/"
KEY = "/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password"
WT = "/tmp/w164"
BUILD = "ugx-2026-12-09z189"

def ser(items):
    return json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--delta", required=True)
    ap.add_argument("--build", default=BUILD)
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
    print(f"items {len(items)}; served plaintext reproduced byte for byte from the parse")
    print(f"gzip(served plaintext) md5 prefix {hashlib.md5(pt).hexdigest()[:16]} vs served name {ent['n'][:16]}")

    byid = {it["id"]: it for it in items}
    delta = {}
    for r in json.load(open(a.delta)):
        i = r.get("id") or r.get("item_id")
        st = r.get("set")
        if not isinstance(st, dict):
            st = {k: v for k, v in r.items() if k not in ("id", "item_id")}
            st = {k: v for k, v in st.items()
                  if k in byid.get(i, {}) and json.dumps(byid[i].get(k), sort_keys=True) != json.dumps(v, sort_keys=True)}
        if st:
            delta[i] = st
    missing = sorted(set(delta) - set(byid))
    assert not missing, f"ids absent from served: {missing}"
    same = [i for i in delta if all(json.dumps(byid[i].get(k), sort_keys=True) == json.dumps(v, sort_keys=True) for k, v in delta[i].items())]
    assert not same, f"delta would not change these ids: {same}"
    print(f"census: {len(delta)} ids, all present in served, none already equal")

    # OPTIONS GUARD. A student's saved answer is a letter index into options, held in their own browser.
    # Nothing here can remap it. So an options delta is allowed only when it edits text in place: same
    # length, and no reordering. A reorder keeps the review key intact and silently re-points every saved
    # answer at a different option, which is worse than a reset because it is invisible.
    for i, fields in delta.items():
        if "options" not in fields:
            continue
        old_o, new_o = byid[i]["options"], fields["options"]
        if len(new_o) != len(old_o):
            sys.exit(f"STOP: {i} options change {len(old_o)} -> {len(new_o)}: an insert or delete cannot be "
                     f"remapped in a student's browser, and leaving it would re-point saved answers")
        if sorted(map(str, old_o)) == sorted(map(str, new_o)) and list(map(str, old_o)) != list(map(str, new_o)):
            sys.exit(f"STOP: {i} options are a reordering of the same text: the review key would not move, so "
                     f"every saved answer would survive pointing at a different option")
    # WHOLE-STRING SETS: report what disappears, not only that the field changed. At z186 a whole-field
    # explanation replace deleted an objective line the writers had written on purpose, and a guard that
    # said "twelve explanations changed and nothing else" was true and useless.
    for i, fields in delta.items():
        for k, v in fields.items():
            if isinstance(v, str) and isinstance(byid[i].get(k), str):
                old_s, new_s = byid[i][k], v
                gone = [w for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-]*", old_s)
                        if w.lower() not in set(x.lower() for x in re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-]*", new_s))]
                if gone:
                    print(f"  DISAPPEARS {i}.{k}: {len(gone)} word(s) not present in the replacement: {' '.join(gone[:12])}"
                          + (" ..." if len(gone) > 12 else ""))

    before = json.loads(body)
    for i, fields in delta.items():
        for k, v in fields.items():
            assert k in byid[i], f"{i} has no field {k}"
            byid[i][k] = v
    newbody = ser(items)
    after = json.loads(newbody)
    note_coherence.assert_clean(after, "this delta")

    assert [it["id"] for it in after] == [it["id"] for it in before], "id order changed"
    diffs = {}
    for it, old in zip(after, before):
        for k in set(it) | set(old):
            if json.dumps(it.get(k), sort_keys=True) != json.dumps(old.get(k), sort_keys=True):
                diffs.setdefault(k, []).append(it["id"])
    print("field diffs:", {k: len(v) for k, v in diffs.items()})
    expected = sorted({k for f in delta.values() for k in f})
    assert sorted(diffs) == expected, f"fields moved {sorted(diffs)} but the delta names {expected}"
    for k in expected:
        assert len(diffs[k]) == len(delta), f"{k} changed on {len(diffs[k])} ids, delta has {len(delta)}"

    gz = gzip.compress(newbody, 6, mtime=0)   # level 6 reproduces the served part size exactly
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
    meta_raw = open(meta_path, "rb").read()
    meta_repo = json.loads(meta_raw)
    assert meta_repo == meta_live, "worktree meta.json is not the served meta.json"
    for x in meta_repo["files"]:
        if x["k"] == "c:ug-items":
            x["n"], x["sz"], x["h"], x["iv"] = name, len(ct), newhash, base64.b64encode(iv).decode()
    open(meta_path, "wb").write(json.dumps(meta_repo, separators=(",", ":")).encode())

    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ver_path = os.path.join(WT, "version.json")
    ver = json.load(open(ver_path))
    ver["build"], ver["at"] = a.build, now
    open(ver_path, "w").write(json.dumps(ver, separators=(",", ":")))
    open(os.path.join(WT, "build.json"), "w").write(json.dumps({"build": a.build, "at": now}, separators=(",", ":")))
    idx_path = os.path.join(WT, "index.html")
    idx = open(idx_path, encoding="utf-8").read()
    idx2 = re.sub(r'(<meta name="ha-build" content=")[^"]+(")', r"\g<1>" + a.build + r"\g<2>", idx, count=1)
    assert idx2 != idx, "index.html build marker not found"
    open(idx_path, "w", encoding="utf-8").write(idx2)
    print("written: part, meta.json, version.json, build.json, index.html")
    return 0

if __name__ == "__main__":
    sys.exit(main())
