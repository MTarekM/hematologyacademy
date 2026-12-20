#!/usr/bin/env python3
"""Pre-push check: every module the page loads must resolve, and every record
that names a chunk must name the one the page actually loads.

Written after the 16 Dec outage. assets/app-*.js carries a static import of
./index-wi9VAw-A.js - an entry name from an older build - and index.html's
importmap is the mechanism that maps such a stale specifier onto the entry that
is actually served. Nothing checked any of it, so a build shipped that broke at
sign-in for every visitor: the app chunk is only imported after the gate.

Usage:
    python3 _dev/check_imports.py             # the worktree as it would be served
    python3 _dev/check_imports.py --remote     # what the origin actually serves
    python3 _dev/check_imports.py --root DIR   # a prepared directory

Exit status 0 only when every reference resolves and every record agrees.
"""
import argparse
import json
import os
import re
import sys
import urllib.request

ORIGIN = "https://mtarekm.github.io/hematologyacademy"
SPEC = re.compile(r'["\']((?:\.{1,2}/)[A-Za-z0-9_./@-]+\.(?:js|css))["\']')
# A hard reference is one the browser will actually fetch: from"...", import"...", import("...").
HARD = re.compile(r'(?:\bfrom|\bimport)\s*\(?\s*["\']((?:\.{1,2}/)[A-Za-z0-9_./@-]+\.(?:js|css))["\']')
ENTRY_LIKE = re.compile(r'(?:^|/)(index-[A-Za-z0-9_-]+\.js)$')


def make_readers(root, remote):
    if remote:
        def read(rel):
            try:
                with urllib.request.urlopen("%s/%s" % (ORIGIN, rel), timeout=30) as r:
                    return r.read().decode("utf-8", "replace") if r.status == 200 else None
            except Exception:
                return None

        def exists(rel):
            try:
                with urllib.request.urlopen("%s/%s" % (ORIGIN, rel), timeout=30) as r:
                    return r.status == 200
            except Exception:
                return False

        def read_bytes(rel):
            try:
                with urllib.request.urlopen("%s/%s" % (ORIGIN, rel), timeout=60) as r:
                    return r.read()
            except Exception:
                return None
    else:
        def read(rel):
            path = os.path.join(root, rel)
            if not os.path.isfile(path):
                return None
            with open(path, "rb") as fh:
                return fh.read().decode("utf-8", "replace")

        def exists(rel):
            return os.path.isfile(os.path.join(root, rel))

        def read_bytes(rel):
            path = os.path.join(root, rel)
            return open(path, "rb").read() if os.path.isfile(path) else None
    return read, exists, read_bytes


def resolve(base_rel, spec):
    return os.path.normpath(os.path.join(os.path.dirname(base_rel), spec)).replace(os.sep, "/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--remote", action="store_true")
    args = ap.parse_args()
    read, exists, read_bytes = make_readers(args.root, args.remote)
    where = "origin" if args.remote else args.root
    problems, notes = [], []

    version = read("version.json")
    if not version:
        print("FAIL: version.json unreadable from %s" % where)
        return 1
    entry_rel = json.loads(version)["entry"].lstrip("/")
    entry_name = os.path.basename(entry_rel)

    index_html = read("index.html")
    if index_html is None:
        print("FAIL: index.html unreadable from %s" % where)
        return 1
    m = re.search(r'<script type="importmap">(\{.*?\})</script>', index_html, re.S)
    imports = json.loads(m.group(1))["imports"] if m else {}
    ha_entry = re.search(r'name="ha-entry" content="([^"]+)"', index_html)
    ha_entry = ha_entry.group(1).lstrip("./") if ha_entry else None

    # 1. the page must load the entry the record names
    if ha_entry != entry_rel:
        problems.append("index.html ha-entry is %s but version.json names %s" % (ha_entry, entry_rel))
    for key, target in imports.items():
        if ENTRY_LIKE.search(target) and os.path.basename(target) != entry_name:
            problems.append("importmap %s -> %s, but the served entry is %s" % (key, target, entry_name))

    entry = read(entry_rel)
    if entry is None:
        print("FAIL: version.json names %s and it does not exist on %s" % (entry_rel, where))
        return 1

    app_specs = [s for s in SPEC.findall(entry) if re.search(r'(?:^|/)app-[A-Za-z0-9_-]+\.js$', s)]
    if not app_specs:
        print("FAIL: %s references no app chunk; loader shape changed, check by hand" % entry_name)
        return 1
    app_rel = resolve(entry_rel, app_specs[0])
    app = read(app_rel)
    if app is None:
        print("FAIL: %s references %s and it does not exist on %s" % (entry_name, app_rel, where))
        return 1

    checked = 0
    warnings = []
    for owner_rel, body in ((entry_rel, entry), (app_rel, app)):
        hard = set(HARD.findall(body))
        for spec in sorted(set(SPEC.findall(body))):
            target = resolve(owner_rel, spec)
            if spec not in hard:
                if not exists(target) and not imports.get("./" + target):
                    warnings.append("%s mentions %s -> %s, which is missing; nothing imports it (preload metadata only)"
                                    % (os.path.basename(owner_rel), spec, target))
                continue
            checked += 1
            if exists(target):
                notes.append("%s -> %s ok" % (os.path.basename(owner_rel), spec))
                continue
            mapped = imports.get("./" + target)
            if mapped:
                mapped_rel = mapped.lstrip("./")
                if exists(mapped_rel):
                    notes.append("%s -> %s mapped by importmap to %s ok" % (os.path.basename(owner_rel), spec, mapped))
                    continue
                problems.append("%s imports %s, importmap maps it to %s which is missing" % (os.path.basename(owner_rel), spec, mapped))
                continue
            problems.append("%s imports %s -> %s is missing and no importmap entry covers it" % (os.path.basename(owner_rel), spec, target))

    # 2. the app chunk must reach the served entry, directly or through the importmap
    for spec in sorted(set(SPEC.findall(app))):
        hit = ENTRY_LIKE.search(spec)
        if not hit:
            continue
        if hit.group(1) == entry_name:
            notes.append("app chunk imports the served entry directly (%s)" % hit.group(1))
        elif imports.get("./" + resolve(app_rel, spec)):
            notes.append("app chunk imports %s, importmap maps it to the served entry" % hit.group(1))
        else:
            problems.append("app chunk imports %s, which is neither the served entry %s nor mapped to it" % (hit.group(1), entry_name))

    # the Step 1 chunk the page names must be named from its own file hash (see
    # _dev/cut_step1_chunk.py); the two payload-hash names cut on 16 Dec are recorded exceptions
    step1 = [n for n in re.findall(r'step1-[0-9a-f]{16}\.js', index_html)]
    for n in sorted(set(step1)):
        raw = read_bytes(n)
        if raw is None:
            problems.append("index.html names %s and it does not exist on %s" % (n, where))
            continue
        import hashlib as _h
        got = _h.sha256(raw).hexdigest()
        want = n[len("step1-"):-len(".js")]
        if got.startswith(want):
            notes.append("%s is its own file hash" % n)
        elif n in ("step1-7dbc7886db9b1eea.js", "step1-bbfdcc1c27ad8caa.js"):
            warnings.append("%s is a payload-hash name from the 16 Dec generator; file hash is %s (recorded exception)" % (n, got[:16]))
        else:
            problems.append("step1 chunk name must be its file hash: %s hashes to %s" % (n, got[:16]))

    # the chunks must PARSE as modules, not merely reference files that exist.
    # 16 Dec: a one-character nav edit left ")" next to "t(" and the bank was down for
    # the owner; the import check passed because it never parsed anything.
    import subprocess
    for label, rel in (("entry", entry_rel), ("app chunk", app_rel)):
        raw = read_bytes(rel)
        if raw is None:
            problems.append("%s %s could not be read for the parse check" % (label, rel))
            continue
        r = subprocess.run(["node", "--input-type=module", "--check"], input=raw, capture_output=True)
        if r.returncode == 0:
            notes.append("%s %s parses as a module" % (label, os.path.basename(rel)))
        else:
            problems.append("%s %s DOES NOT PARSE as a module: %s" % (label, os.path.basename(rel),
                            r.stderr.decode("utf-8", "replace").strip().splitlines()[:3]))

    print("checked %d module references on %s (entry %s, app %s)" % (checked, where, entry_name, app_rel))
    for n in notes:
        print("  " + n)
    for w in warnings:
        print("  WARN " + w)
    if problems:
        print("\nFAIL")
        for p in problems:
            print("  " + p)
        return 1
    print("\nPASS: every referenced module resolves and every record names the entry the page loads")
    return 0


if __name__ == "__main__":
    sys.exit(main())
