#!/usr/bin/env python3
"""Refuse a pack when a patch carries a field the schema map does not name.

The MRCP served schema is a named-field map, so any field a patch carries and the
map does not name vanishes at pack time with no error. That is how a reset field
would be lost: not by being rejected, by being forgotten.

The guard prints coverage, not only findings: how many items were read, how many
distinct fields they carry, how many of those the map names, how many it does
not, and for every field the map deliberately drops, how many items carry it.
A map entry no item uses is printed too, because a map that has drifted from the
payload is the same defect one step earlier.

usage: patch_field_guard.py --input FILE --map FILE [--label TEXT] [--quiet]
exit 0 clean, 1 refused, 2 unusable input
"""
import argparse, json, sys, collections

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
    ap.add_argument("--input", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    try:
        data = json.load(open(a.input))
    except Exception as e:
        print("REFUSED: cannot read input %s: %s" % (a.input, e))
        return 2
    try:
        smap = json.load(open(a.map))
        fields = smap["fields"]
    except Exception as e:
        print("REFUSED: cannot read schema map %s: %s" % (a.map, e))
        return 2
    items = items_of(data)
    if not items:
        print("REFUSED: no items with an id found in %s. An empty population is not a pass." % a.input)
        return 2

    seen = collections.Counter()
    for it in items:
        for f in it:
            seen[f] += 1

    unknown = {f: n for f, n in seen.items() if f not in fields}
    drops = [(f, fields[f], seen.get(f, 0)) for f in fields if fields[f].get("to") is None]
    unused = [f for f in fields if f not in seen]

    lab = (" " + a.label) if a.label else ""
    print("=== patch field guard%s ===" % lab)
    print("items read            %d" % len(items))
    print("distinct fields       %d" % len(seen))
    print("named by the map      %d" % len([f for f in seen if f in fields]))
    print("not named by the map  %d" % len(unknown))
    print("map entries           %d (%d unused by this input)" % (len(fields), len(unused)))
    for f, d, n in sorted(drops, key=lambda x: -x[2]):
        print("  dropped by decision %-14s carried by %d item(s): %s" % (f, n, d.get("why", "")))
    if unused:
        print("  map entries this input never carries: %s" % ", ".join(sorted(unused)))
    if unknown:
        print("\nREFUSED: %d field(s) carried by the patch are absent from the schema map." % len(unknown))
        for f, n in sorted(unknown.items(), key=lambda x: -x[1]):
            print("  %-16s carried by %d of %d items" % (f, n, len(items)))
        print("\nthe map it was checked against: %s" % a.map)
        print("schema: %s" % smap.get("schema", "(unnamed)"))
        print("fields named: %s" % ", ".join(sorted(fields)))
        print("\nA field the transform does not name is dropped at pack time without an error,")
        print("so either the map gains the field or the patch stops carrying it. Decide which.")
        return 1
    if not a.quiet:
        print("\nPASS: every field this patch carries is named by the map.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
