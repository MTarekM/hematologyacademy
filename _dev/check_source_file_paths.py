#!/usr/bin/env python3
"""Gate: no served item may carry a source_file path that does not resolve on the machine that builds it.

The served c:ug-items payload carried 1,690 source_file values pointing at /downloads/w3/src/NBK*.txt
and /tmp/src/NBK*.txt. Neither directory exists here, so every one of those paths is dead, and a dead
path in the payload is a citation nobody can check.

usage: check_source_file_paths.py FILE... [--forbid]
  FILE      a JSON list of items, a decrypted .json dump, or a step1-*.js chunk
  --forbid  any item carrying source_file at all fails the gate (the strip build runs this way)

Prints its totals on the clean path, so a pass is a number and not a silence.
"""
import json, os, sys


def load_items(path):
    t = open(path, encoding="utf-8").read()
    if path.endswith(".js"):
        t = t[t.index("["):t.rindex("]") + 1]
    data = json.loads(t)
    if isinstance(data, dict):
        data = data.get("items") or data.get("rows") or []
    return data


def check(path, forbid):
    items = load_items(path)
    carrying = [x for x in items if "source_file" in x]
    values = [x["source_file"] for x in carrying if x.get("source_file")]
    resolved = [v for v in values if isinstance(v, str) and os.path.exists(v)]
    missing = [v for v in values if not (isinstance(v, str) and os.path.exists(v))]
    print("%-40s items %d | source_file key %d | non-empty %d | resolves %d | missing %d" % (
        os.path.basename(path), len(items), len(carrying), len(values), len(resolved), len(missing)))
    for v in sorted(set(missing))[:5]:
        print("    dead path  %s" % v)
    bad = bool(missing) or (forbid and carrying)
    return bad, len(items), len(carrying), len(missing)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    forbid = "--forbid" in sys.argv
    if not args:
        sys.exit(__doc__)
    failed = False
    for p in args:
        bad, _, _, _ = check(p, forbid)
        failed = failed or bad
    if forbid:
        print("GATE           %s (--forbid: any source_file key fails)" % ("FAIL" if failed else "PASS"))
    else:
        print("GATE           %s (every source_file path must resolve)" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
