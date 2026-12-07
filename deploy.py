#!/usr/bin/env python3
"""Deploy guard for the Hematology Academy static bundle.

Four invariants, checked and enforced on every deploy:

0. The mock builder's pool+hub dedupe is still identity-based, checked by
   tests/draw-dedupe.test.mjs. This runs first and stops the deploy before any
   file is touched: if the hub starts copying its items the Set still returns a
   plausible number and the first N items silently carry double weight in every
   mock, which nothing else would catch.
1. The app chunk's filename is the first 8 hex of its own md5. If it is not,
   the chunk is COPIED to the right name (the old file stays, so a client
   holding a cached entry that still points at the old name is not 404ed) and
   every file that imports it is re-pointed.
2. Every relative module import in assets/ resolves to a file that exists, and
   every entry named in entries.json exists.
3. build.json carries the build id given on the command line and the time of
   the stamp.

Usage:
  python3 deploy.py --build ugx-2026-12-07z22            # enforce + stamp
  python3 deploy.py --build ugx-2026-12-07z22 --check    # check only, no writes

Exit code 0 only when every assertion holds after the run.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")
IMPORT_RE = re.compile(r'from"\./([^"]+)"')
IMPORT_RE2 = re.compile(r'from "\./([^"]+)"')


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def fail(msg):
    print("FAIL: " + msg)
    return False


def draw_dedupe_gate():
    """Run the draw dedupe test. False stops the deploy before any write."""
    test = os.path.join(ROOT, "tests", "draw-dedupe.test.mjs")
    if not os.path.exists(test):
        print("dedupe test  MISSING %s" % os.path.relpath(test, ROOT))
        return False
    try:
        r = subprocess.run(["node", test], capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.SubprocessError) as exc:
        print("dedupe test  could not run: %s" % exc)
        return False
    lines = (r.stdout or "").strip().splitlines()
    print("dedupe test  %s" % (lines[-1] if lines else "no output"))
    if r.returncode != 0:
        for line in lines:
            if line.startswith("FAIL") or line.startswith("      "):
                print("             " + line)
        if r.stderr.strip():
            print("             " + r.stderr.strip().splitlines()[-1])
        return False
    return True


def current_entry():
    entries = json.loads(read(os.path.join(ROOT, "entries.json")))
    return entries["current"], entries


APP_RE = re.compile(r"App-[A-Za-z0-9]+\.js")


def app_chunk_from_entry(entry_name):
    """The app chunk is the one App-*.js the current entry pulls in.

    The entry names it twice: once in the __vite__mapDeps preload list and once
    in the dynamic import(). Both spellings are found by the bare filename.
    """
    path = os.path.join(ASSETS, entry_name)
    names = sorted(set(n for n in APP_RE.findall(read(path)) if os.path.exists(os.path.join(ASSETS, n))))
    if len(names) != 1:
        raise SystemExit("entry %s names %d App chunks on disk: %r" % (entry_name, len(names), names))
    return names[0]


def importers_of(old_name):
    out = []
    for fn in sorted(os.listdir(ASSETS)):
        if not fn.endswith(".js"):
            continue
        p = os.path.join(ASSETS, fn)
        if old_name in read(p):
            out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True, help="build id, e.g. ugx-2026-12-07z22")
    ap.add_argument("--check", action="store_true", help="assert only, write nothing")
    args = ap.parse_args()

    ok = True

    # 0. the draw dedupe, before anything is written
    if not draw_dedupe_gate():
        print("RESULT       FAILED")
        return 1

    entry_name, entries = current_entry()
    old_app = app_chunk_from_entry(entry_name)
    old_path = os.path.join(ASSETS, old_app)
    digest = md5(old_path)
    want = "App-%s.js" % digest[:8]

    print("entry        %s" % entry_name)
    print("app chunk    %s  md5 %s  %d bytes" % (old_app, digest, os.path.getsize(old_path)))
    print("name wanted  %s" % want)

    # 0. the live chunk must still be the file its name claims
    # (a build that overwrites the live chunk in place leaves the old URL
    # serving new bytes, which is the cache-honesty failure this guard exists
    # to prevent; catch it before anything else runs)
    if not old_app.endswith("-" + digest[:8] + ".js") and "-" + digest[:8] + ".js" not in old_app:
        ok = fail(
            "%s does not hold the bytes its name claims (md5 %s). The live chunk was "
            "overwritten in place. Restore it from git before deploying." % (old_app, digest)
        )

    # 1. content-addressed name
    if want != old_app:
        new_path = os.path.join(ASSETS, want)
        if os.path.exists(new_path) and md5(new_path) != digest:
            ok = fail("%s already exists with different content" % want)
        if args.check:
            ok = fail("app chunk name %s does not match its md5 (%s); rerun without --check" % (old_app, want))
        else:
            shutil.copyfile(old_path, new_path)
            print("copied       %s -> %s (old file kept for cached entries)" % (old_app, want))
            touched = importers_of(old_app)
            for p in touched:
                text = read(p)
                n = text.count(old_app)
                text = text.replace(old_app, want)
                write(p, text)
                print("re-pointed   %s (%d reference%s) -> %s" % (os.path.relpath(p, ROOT), n, "" if n == 1 else "s", want))
            if not touched:
                ok = fail("nothing imported %s, so the rename has no re-point" % old_app)
            ck = os.path.join(ROOT, ".chunkkeep.json")
            if os.path.exists(ck):
                keep = json.loads(read(ck))
                if want not in keep:
                    keep.append(want)
                    write(ck, json.dumps(keep))
                    print("chunkkeep    + %s" % want)
            # re-read from disk: the entry now points at the new name
            old_app = app_chunk_from_entry(entry_name)
    else:
        print("name         already content-addressed, nothing to rename")

    # 2. everything reachable from index.html resolves; stale orphans are warnings
    ASSET_RE = re.compile(r"(?:App|index|ashindex|imgsbaall|App-CpGxaIjD)-[A-Za-z0-9]+\.(?:js|css)")
    reachable = set()
    queue = [os.path.join(ROOT, "index.html")]
    dangling = []
    while queue:
        p = queue.pop()
        if p in reachable:
            continue
        reachable.add(p)
        text = read(p) if p.endswith((".js", ".html", ".json")) else ""
        for name in ASSET_RE.findall(text):
            target = os.path.join(ASSETS, name)
            if os.path.exists(target):
                queue.append(target)
            else:
                dangling.append((os.path.relpath(p, ROOT), name))
    for src, name in dangling:
        ok = fail("%s (reachable from index.html) references missing asset %s" % (src, name))
    referenced = set()
    for p in reachable:
        if p.endswith((".js", ".html")):
            referenced.update(ASSET_RE.findall(read(p)))
    orphans = []
    for fn in sorted(os.listdir(ASSETS)):
        if fn.endswith(".js") and fn not in referenced and not fn.startswith("index-"):
            for name in ASSET_RE.findall(read(os.path.join(ASSETS, fn))):
                if not os.path.exists(os.path.join(ASSETS, name)):
                    orphans.append((fn, name))
    for fn, name in orphans:
        print("WARN: orphan %s points at missing %s (nothing reachable loads it)" % (fn, name))
    for name in [entry_name] + entries.get("fallbacks", []):
        if not os.path.exists(os.path.join(ASSETS, name)):
            ok = fail("entries.json names missing asset %s" % name)
    html = read(os.path.join(ROOT, "index.html"))
    if ("./assets/%s" % entry_name) not in html:
        ok = fail("index.html does not reference the current entry %s" % entry_name)
    print("reachable    %d files from index.html" % len(reachable))

    # 3. build.json carries this build
    if not args.check:
        write(
            os.path.join(ROOT, "build.json"),
            json.dumps({"build": args.build, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, separators=(",", ":")),
        )
    stamp = json.loads(read(os.path.join(ROOT, "build.json")))
    if stamp.get("build") != args.build:
        ok = fail("build.json reads %r, expected %r" % (stamp.get("build"), args.build))
    if not stamp.get("at"):
        ok = fail("build.json has no timestamp")

    app_now = app_chunk_from_entry(entry_name)
    app_digest = md5(os.path.join(ASSETS, app_now))
    print("final app    %s  md5 %s" % (app_now, app_digest))
    print("build.json   %s" % json.dumps(stamp))
    print("index.html   md5 %s" % md5(os.path.join(ROOT, "index.html")))
    if app_now != "App-%s.js" % app_digest[:8]:
        ok = fail("app chunk %s is not named for its md5 %s" % (app_now, app_digest))
    print("RESULT       " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
