#!/usr/bin/env python3
"""publish_guard.py - a pack may neither drop a served item nor add an unreviewed one.

WHY: the eight chapter working files covered 2,136 of the 3,838 served Step 1 items; 1,480 served
items sit in twelve chapters with no working file at all and 222 sit inside the eight chapters whose
file does not carry them. A publish that packs from files would silently drop them. That is the
removal side. The addition side is the same leniency pointed the other way: a pack that carries ids
which are not served can put items on the site that nobody reviewed as new.

Two manifests, no third way to publish:
  allow      {id: reason} for a served id that may disappear
  new_items  {"ids": {id: reason}, "families": [{"prefix": ..., "reason": ...}]} for an id that is
             not served and may be published
Both require a non-empty reason. An entry with no reason is refused rather than applied, because an
unexplained change is the exact failure this check exists to stop. A family entry lets one reason
cover a block of ids, which is how a legacy block is recorded as "kept for provenance, do not
publish" rather than judged ninety-eight times.

WHAT IT PRINTS: the served population by file, bytes and sha256, the sha256 of the served id set, and
the same for every pack input, so a pass is a statement about a NAMED population.

WHAT IT DOES NOT DO: it compares id presence, not content. An id present with different content
passes here and needs a different check.
"""
import argparse
import hashlib
import json
import sys


def sha256_file(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def rows_of(p):
    with open(p, encoding="utf-8") as fh:
        d = json.load(fh)
    if isinstance(d, list):
        return d
    for k in ("items", "rows", "questions"):
        if isinstance(d.get(k), list):
            return d[k]
    return []


def ids_of(p):
    items = rows_of(p)
    return [str(it.get("id")) for it in items if isinstance(it, dict) and it.get("id")]


def id_set_sha(ids):
    return hashlib.sha256("\n".join(sorted(set(ids))).encode()).hexdigest()


def load_reasons(path, label, echo=print):
    """Returns (ids_map, families). Refuses any entry that carries no reason."""
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    ids, families = {}, []
    if isinstance(raw, dict) and ("ids" in raw or "families" in raw):
        for k, v in (raw.get("ids") or {}).items():
            if not str(v or "").strip():
                echo("== REFUSED: %s entry %r carries no reason. An unexplained change is the failure this check exists to stop." % (label, k))
                sys.exit(2)
            ids[str(k)] = str(v)
        for f in (raw.get("families") or []):
            pre = str(f.get("prefix") or "").strip()
            why = str(f.get("reason") or "").strip()
            if not pre or not why:
                echo("== REFUSED: a %s family entry is missing its prefix or its reason (%r)." % (label, f))
                sys.exit(2)
            families.append((pre, why))
    elif isinstance(raw, dict):
        for k, v in raw.items():
            if not str(v or "").strip():
                echo("== REFUSED: %s entry %r carries no reason. An unexplained change is the failure this check exists to stop." % (label, k))
                sys.exit(2)
            ids[str(k)] = str(v)
    else:
        echo("== REFUSED: %s is not a JSON object, so no reason was recorded for anything." % label)
        sys.exit(2)
    echo("== %s: %d id(s) and %d family/families, each with a reason (%s)" % (label, len(ids), len(families), path))
    return ids, families


def covered(iid, ids, families):
    if iid in ids:
        return ids[iid]
    for pre, why in families:
        if iid.startswith(pre):
            return why
    return None


def check_ids(served_ids, pack_ids, allow_ids=None, allow_families=None,
              new_ids=None, new_families=None, echo=print):
    """The verdict, as data. Both sides of the guard, one function, so a caller
    cannot run half of it. Returns a dict; ok is the only thing a packer needs."""
    allow_ids, allow_families = (allow_ids or {}), (allow_families or [])
    new_ids, new_families = (new_ids or {}), (new_families or [])
    served_set, pack_set = set(served_ids), set(pack_ids)
    missing = sorted(i for i in (served_set - pack_set) if covered(i, allow_ids, allow_families) is None)
    allowed_used = sorted(i for i in (served_set - pack_set) if covered(i, allow_ids, allow_families) is not None)
    added = sorted(pack_set - served_set)
    uncovered_add = [i for i in added if covered(i, new_ids, new_families) is None]
    covered_add = [i for i in added if covered(i, new_ids, new_families) is not None]

    echo("-- served ids absent from the pack and not allowed: %d" % len(missing))
    if missing:
        echo("   " + ", ".join(missing[:50]) + (" ..." if len(missing) > 50 else ""))
    if allowed_used:
        echo("-- allowed to disappear with a reason: %d (%s)" % (len(allowed_used), ", ".join(allowed_used[:20])))
    echo("-- ids in the pack that are not served: %d, of which %d carry a new-items reason and %d DO NOT"
         % (len(added), len(covered_add), len(uncovered_add)))
    if uncovered_add:
        echo("   UNREVIEWED ADDITIONS: " + ", ".join(uncovered_add[:50]) + (" ..." if len(uncovered_add) > 50 else ""))
    ok = True
    if missing:
        echo("== REFUSED: this pack would drop %d served item(s) that students can answer today. Do not write it. "
             "Either the item is restored to a pack input, or its removal is recorded with a reason in the allow file." % len(missing))
        ok = False
    if uncovered_add:
        echo("== REFUSED: this pack would publish %d item(s) that are not served and carry no new-items reason. "
             "A new item is a decision, not a side effect: name it, or name its family, in the new-items manifest." % len(uncovered_add))
        ok = False
    if ok:
        echo("== PASS: every one of the %d served ids is in this pack, and every one of the %d added id(s) carries a reason. Served id set %s."
             % (len(served_set), len(added), id_set_sha(served_ids)[:16]))
    return {"ok": ok, "missing": missing, "allowed": allowed_used, "added": added,
            "uncovered_add": uncovered_add, "covered_add": covered_add,
            "served_id_set_sha": id_set_sha(served_ids), "served": len(served_set), "pack": len(pack_set)}


def check_files(served, pack_ids, allow=None, new_items=None, echo=print, pin=None):
    """check_ids against a served dump file, printing the population it read first.

    A guard that could not run must not clear a pack, so two shapes of non-run are refusals here:
    a served file that parses but carries no ids (nothing compared, everything passes), and a served
    file that is not the population this publish is meant to preserve (--pin names the dump sha256,
    the id-set sha256 and the item count). The guard also prints its own sha256, so a pass names the
    code that produced it a week later.
    """
    echo("== GUARD: publish_guard.py sha256 %s" % sha256_file(__file__))
    served_ids = ids_of(served)
    echo("== POPULATION: served id set %s from %s (sha256 %s, %d items, %d distinct ids)"
         % (id_set_sha(served_ids)[:16], served, sha256_file(served), len(served_ids), len(set(served_ids))))
    if not served_ids:
        echo("== REFUSED: the served dump %r yielded 0 ids, so nothing was compared and this pass would "
             "clear every pack. A guard that could not read its population has not run." % served)
        return {"ok": False, "missing": [], "allowed": [], "added": [], "uncovered_add": [],
                "covered_add": [], "served_id_set_sha": id_set_sha(served_ids), "served": 0, "pack": len(set(pack_ids))}
    if pin:
        with open(pin, encoding="utf-8") as fh:
            want = json.load(fh)
        bad = []
        if want.get("dump_sha256") and want["dump_sha256"] != sha256_file(served):
            bad.append("dump sha256 %s != pinned %s" % (sha256_file(served)[:16], str(want["dump_sha256"])[:16]))
        if want.get("id_set_sha256") and want["id_set_sha256"] != id_set_sha(served_ids):
            bad.append("id-set sha256 %s != pinned %s" % (id_set_sha(served_ids)[:16], str(want["id_set_sha256"])[:16]))
        if want.get("items") is not None and int(want["items"]) != len(set(served_ids)):
            bad.append("item count %d != pinned %d" % (len(set(served_ids)), int(want["items"])))
        if bad:
            echo("== REFUSED: the served dump is not the population pinned for this publish (%s)." % "; ".join(bad))
            return {"ok": False, "missing": [], "allowed": [], "added": [], "uncovered_add": [],
                    "covered_add": [], "served_id_set_sha": id_set_sha(served_ids), "served": len(set(served_ids)), "pack": len(set(pack_ids))}
        echo("== PIN: %s matches (dump sha, id-set sha, %d items)" % (pin, len(set(served_ids))))
    allow_ids, allow_families = load_reasons(allow, "ALLOWED REMOVALS", echo) if allow else ({}, [])
    new_ids, new_families = load_reasons(new_items, "NEW ITEMS MANIFEST", echo) if new_items else ({}, [])
    return check_ids(served_ids, pack_ids, allow_ids, allow_families, new_ids, new_families, echo)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--served", required=True, help="the served dump: the population a pass is a statement about")
    ap.add_argument("--pack", required=True, action="append", help="a pack input file; repeat for each")
    ap.add_argument("--allow", help="JSON of removals: {id: reason}, or {ids: {...}, families: [...]}")
    ap.add_argument("--new-items", dest="new_items", help="JSON of additions: {ids: {...}, families: [{prefix, reason}]}")
    ap.add_argument("--pin", help="JSON naming the expected served dump sha256, id-set sha256 and item count")
    a = ap.parse_args(argv)
    pack_ids = []
    for p in a.pack:
        ids = ids_of(p)
        rows = rows_of(p)
        print("== PACK INPUT: %s (sha256 %s, %d rows, %d with an id)" % (p, sha256_file(p), len(rows), len(ids)))
        if rows and not ids:
            print("== REFUSED: pack input %r has %d rows and none carries an id field, so it is a mis-shaped "
                  "input rather than an empty chapter. Refusing rather than counting it as nothing." % (p, len(rows)))
            return 2
        pack_ids += ids
    res = check_files(a.served, pack_ids, a.allow, a.new_items, pin=a.pin)
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
