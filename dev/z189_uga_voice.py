#!/usr/bin/env python3
"""z189: the ugA voice pass (334 items) as an id delta on the served Step 1 chunk.

Base is the chunk index.html names right now, fetched from the site. Refuses to
write unless: the served text re-serialises byte for byte, the id list and every
n are unchanged, the count stays 3630, all 334 ugA ids are present and no ugA id
is added or lost, and every changed id is a ugA id.

usage: z189_uga_voice.py --delta FILE --build ugx-2026-12-09z189 [--write]
"""
import argparse, hashlib, json, os, re, sys, urllib.request, datetime

BASE = "https://mtarekm.github.io/hematologyacademy/"
WT = "/tmp/w164"
PREFIX = "window.__UGDATA="

def get(url):
    with urllib.request.urlopen(url, timeout=180) as r:
        return r.read()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--delta", required=True)
    ap.add_argument("--build", default="ugx-2026-12-09z189")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    html = get(BASE + "index.html").decode()
    m = re.search(r'<script src="\./(step1-[a-z0-9]+\.js)"></script>', html)
    assert m, "cannot find the step1 script tag in the served index.html"
    name = m.group(1)
    raw = get(BASE + name)
    md5 = hashlib.md5(raw).hexdigest()
    print(f"served chunk {name} {len(raw)} bytes md5 {md5}")
    assert md5[:8] == name[len("step1-"):-3], "served chunk name is not its own md5 prefix"
    text = raw.decode()
    assert text.startswith(PREFIX) and text.endswith("]"), "chunk is not window.__UGDATA=[...]"
    items = json.JSONDecoder().raw_decode(text, len(PREFIX))[0]
    reser = PREFIX + json.dumps(items, ensure_ascii=True, separators=(",", ":"))
    assert reser == text, "re-serialisation does not reproduce the served chunk"
    print(f"items {len(items)}; served chunk reproduced byte for byte from the parse")

    before = json.loads(json.dumps(items))
    rows = json.load(open(a.delta))
    byid = {it["id"]: it for it in items}
    uga_served = [i for i in byid if i.startswith("ugA-")]
    file_ids = [r["id"] for r in rows]
    print(f"file rows {len(rows)}, unique ids {len(set(file_ids))}, ugA ids in served {len(uga_served)}")
    assert len(rows) == len(set(file_ids)), "file has duplicate ids"
    missing = sorted(set(file_ids) - set(byid))
    assert not missing, f"ids absent from served: {missing[:10]}"
    assert len(uga_served) == len(file_ids), f"served has {len(uga_served)} ugA ids, file has {len(file_ids)}"
    assert set(uga_served) == set(file_ids), "file ids and served ugA ids are not the same set"
    assert all(i.startswith("ugA-") for i in file_ids), "file carries a non-ugA id"

    delta = {}
    for r in rows:
        i = r["id"]
        st = {k: v for k, v in r.items() if k != "id"
              and k in byid[i]
              and json.dumps(byid[i][k], sort_keys=True) != json.dumps(v, sort_keys=True)}
        if st:
            delta[i] = st
    fields = sorted({k for f in delta.values() for k in f})
    print(f"ids that change {len(delta)} of {len(rows)}; fields {fields}")

    n_before = {it["id"]: it.get("n") for it in items}
    order_before = [it["id"] for it in items]
    for i, f in delta.items():
        for k, v in f.items():
            byid[i][k] = v
    newtext = PREFIX + json.dumps(items, ensure_ascii=True, separators=(",", ":"))
    after = json.JSONDecoder().raw_decode(newtext, len(PREFIX))[0]

    assert [it["id"] for it in after] == order_before, "id order changed"
    assert len(after) == len(order_before) == 3630, f"count moved to {len(after)}"
    assert {it["id"]: it.get("n") for it in after} == n_before, "an n moved"
    diffs = {}
    for it, old in zip(after, before):
        for k in set(it) | set(old):
            if json.dumps(it.get(k), sort_keys=True) != json.dumps(old.get(k), sort_keys=True):
                diffs.setdefault(k, []).append(it["id"])
    outside = sorted({i for v in diffs.values() for i in v if not i.startswith("ugA-")})
    assert not outside, f"change outside ugA: {outside[:10]}"
    assert sorted(diffs) == fields, f"fields moved {sorted(diffs)} but the file names {fields}"
    assert set(diffs) <= set(fields), f"unexpected fields moved: {sorted(set(diffs)-set(fields))}"
    print("field diffs:", {k: len(v) for k, v in diffs.items()})
    for k, ids in diffs.items():
        print(f"  {k}: {len(ids)} ids, e.g. {ids[:5]}")

    # the correct answer must survive an option reorder: where the answer index moved,
    # it has to point at the same option text, unless the option itself was renamed
    renamed = []
    for i, old in zip(after, before):
        if old.get("answer") == i.get("answer"):
            continue
        so, ro = old.get("options") or [], i.get("options") or []
        ao, an = old.get("answer"), i.get("answer")
        ot = so[ao] if isinstance(ao, int) and ao < len(so) else None
        nt = ro[an] if isinstance(an, int) and an < len(ro) else None
        if ot != nt:
            renamed.append((i["id"], ot, nt))
    print(f"answer index moved with the same correct option text on {len(diffs.get('answer', [])) - len(renamed)} ids")
    for i, ot, nt in renamed:
        print(f"  correct option renamed: {i}: {str(ot)[:90]!r} -> {str(nt)[:90]!r}")
    assert len(renamed) <= 1, f"{len(renamed)} items changed which option is correct"

    frozen = json.load(open(os.path.join(WT, "dev", "step1-id-n-map.json")))
    fmap = frozen.get("map") or frozen.get("ids") or frozen
    if isinstance(fmap, dict):
        moved = [i for i in order_before if i in fmap and fmap[i] != n_before[i]]
        print(f"frozen map: {len(fmap)} ids, renumbered {len(moved)}")
        assert not moved, f"renumbered vs frozen map: {moved[:10]}"
    else:
        print("frozen map shape unrecognised, keys:", list(frozen)[:5])
        assert False, "cannot check the frozen map"

    out = newtext.encode()
    newname = "step1-" + hashlib.md5(out).hexdigest()[:8] + ".js"
    print(f"new chunk {newname} {len(out)} bytes ({len(out)-len(raw):+d} vs served)")
    if not a.write:
        print("dry run: nothing written")
        return

    open(os.path.join(WT, newname), "wb").write(out)
    idx = os.path.join(WT, "index.html")
    h = open(idx, encoding="utf-8").read()
    h2, n = re.subn(r'<script src="\./step1-[a-z0-9]+\.js"></script>', f'<script src="./{newname}"></script>', h)
    assert n == 1, f"repointed {n} script tags"
    open(idx, "w", encoding="utf-8", newline="").write(h2)
    now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    open(os.path.join(WT, "build.json"), "w").write(json.dumps({"build": a.build, "at": now}, separators=(",", ":")))
    ver = json.load(open(os.path.join(WT, "version.json")))
    ver["build"], ver["at"] = a.build, now
    open(os.path.join(WT, "version.json"), "w").write(json.dumps(ver, separators=(",", ":")))
    print(f"wrote {newname}, repointed index.html, build {a.build} at {now}")

if __name__ == "__main__":
    main()
