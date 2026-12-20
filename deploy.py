#!/usr/bin/env python3
"""RETIRED - belongs to the earlier pipeline. Kept for history; it refuses to run.

The live deploy lane does not use this script. It names app chunks
app-<first 16 hex of sha256> and entries entry-<first 16 hex of sha256>, and
re-points index.html at the new entry. The invariants below describe the
earlier md5-based pipeline and are not the live rule.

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
    if not lines:
        print("dedupe test  FAILED to run (exit %d), reason below" % r.returncode)
    else:
        print("dedupe test  %s" % lines[-1])
    if r.returncode != 0:
        for line in lines:
            if line.startswith("FAIL") or line.startswith("      "):
                print("             " + line)
        if r.stderr.strip():
            # the last line of a node traceback is the version banner, which says
            # nothing about the failure; print the first line that names it.
            err = r.stderr.strip().splitlines()
            named = [l for l in err if l.startswith("Error:") or l.strip().startswith("Error:") or l.startswith("throw ")]
            print("             " + (named[0] if named else err[0]))
        return False
    return True


def html_entry(html):
    """The entry index.html actually loads. version.json must name this, not entries.json current:
    a manual stub retarget after the content-address step moves index.html and leaves entries.json behind."""
    # Read the pointer the site itself uses, then fall back to any script tag.
    # This used to require an md5-hex entry name (index-[0-9a-f]{8}.js), which
    # every build until 11 Dec 2026 happened to have; the first tool-hashed
    # entry (index-DSsTPa3t.js) was refused as if index.html named nothing.
    m = re.search(r'name="ha-entry"\s+content="\.?/?([^"]+)"', html)
    if m:
        return m.group(1).split('/')[-1]
    m = re.search(r'assets/([A-Za-z0-9._-]+\.js)', html)
    if not m:
        raise SystemExit("index.html names no entry: no meta ha-entry and no assets/<name>.js script")
    return m.group(1)


def current_entry():
    """The entry the site actually loads: index.html's own reference, not entries.json.

    entries.json lags after a content-address step (it named index-c90254ab while index.html
    loaded index-5541d270), and resolving the app chunk through it made this guard check a
    chunk the site no longer serves. index.html is the only file the browser reads first, so
    it wins; entries.json is the fallback for a tree where index.html names no entry."""
    html = read(os.path.join(ROOT, "index.html"))
    live = html_entry(html)          # SystemExit if index.html names no entry
    ep = os.path.join(ROOT, "entries.json")
    if os.path.exists(ep):
        try:
            entries = json.loads(read(ep))
        except Exception:
            entries = {}
        stale = entries.get("current")
        if stale and stale != live:
            print("entries      RETIRED AND STALE: entries.json says %s, index.html loads %s. "
                  "Not read for resolution; index.html is the only source of what the site serves."
                  % (stale, live))
        else:
            print("entries      retired: entries.json not read for resolution")
    else:
        entries = {}
        print("entries      retired: no entries.json")
    return live, entries


APP_RE = re.compile(r"App-[A-Za-z0-9]+\.js")
LAZY_RE = re.compile(r"import\(\s*[`\"']\./([A-Za-z0-9._-]+\.js)[`\"']")
STATIC_RE = re.compile(r'from\s*"\./([A-Za-z0-9._-]+\.js)"')


def app_chunk_from_entry(entry_name):
    """The app chunk is the chunk the current entry loads lazily.

    This used to match the spelling App-<hash>.js, which was true of every
    build until 11 Dec 2026 and false of the first build that used the tool's
    own naming (app-<hash>.js). The guard then refused a chunk that was
    perfectly well referenced, because it was recognising a name instead of
    asking the entry which chunk it loads. Ask the entry:

      * every ./x.js the entry lazy-imports is a candidate,
      * minus anything it imports statically (that is a dependency, not the app),
      * minus itself,
      * and if more than one survives, the largest is the app chunk.

    A naming convention is not a fact about the graph; the import is.
    """
    path = os.path.join(ASSETS, entry_name)
    text = read(path)
    lazy = sorted(set(LAZY_RE.findall(text)))
    static = set(STATIC_RE.findall(text))
    cands = [n for n in lazy if n not in static and n != entry_name
             and os.path.exists(os.path.join(ASSETS, n))]
    if not cands:
        raise SystemExit(
            "entry %s lazy-imports no chunk besides its dependencies "
            "(lazy %r, static %r)" % (entry_name, lazy, sorted(static)))
    cands.sort(key=lambda n: os.path.getsize(os.path.join(ASSETS, n)), reverse=True)
    return cands[0]


def lazy_refs(app_name):
    """Every chunk the given app chunk lazy-imports, by bare name."""
    path = os.path.join(ASSETS, app_name)
    if not os.path.exists(path):
        return []
    return sorted(set(LAZY_RE.findall(read(path))))


def export_form(path):
    """'function' when the module's export is a function, 'const' when it is a
    value captured at module evaluation, 'unknown' otherwise.

    Why this exists: on 11 Dec 2026 a rebuild of lhimg-*.js was 121 B against
    the served 99 B, and the difference was exactly this - the served chunk
    exported a function that reads the payload on every call, the rebuild
    exported a constant captured once. The consumer retries for 1500 ms when
    the payload is present but the image list is not yet filled, and against a
    constant that retry can never fire. Nothing in the graph audit noticed,
    because both chunks resolve. A chunk whose exported FORM changed shape is
    a regression the graph should catch, so this compares the form of every
    lazily-loaded chunk the new app imports with the form of the chunk of the
    same stem that the previously served app imports.
    """
    if not os.path.exists(path):
        return 'unknown'
    t = read(path)
    if re.search(r'export\s+(async\s+)?function\s', t):
        return 'function'
    m = re.search(r'export\s*\{([^}]*)\}', t)
    if m:
        for part in m.group(1).split(','):
            local = part.split(' as ')[0].strip()
            if not local:
                continue
            if re.search(r'function\s+' + re.escape(local) + r'\b', t):
                return 'function'
            if re.search(r'(?:var|let|const)\s+' + re.escape(local) + r'\s*=\s*(async\s+)?(function|\()', t):
                return 'function'
        return 'const'
    return 'unknown'


def importers_of(old_name):
    out = []
    for fn in sorted(os.listdir(ASSETS)):
        if not fn.endswith(".js"):
            continue
        p = os.path.join(ASSETS, fn)
        if old_name in read(p):
            out.append(p)
    return out



BUILD_NAME_PATTERNS = [
    r"App-[A-Za-z0-9]+\.js",
    r"index-[A-Za-z0-9]+\.js",
    r"step1-[0-9a-f]{8}\.js",
    r"registry-[A-Za-z0-9]+\.js",
    r"candidate-[A-Za-z0-9]+\.js",
    r"smoke-entry-[A-Za-z0-9]+\.js",
    r"ashindex-[A-Za-z0-9]+\.js",
    r"lhimg-[A-Za-z0-9]+\.js",
    r"imgsbaall-[A-Za-z0-9]+\.js",
    r"[0-9a-f]{16}\.bin",
]


def trim_entries(dry):
    """Drop fallback entries whose file is gone, and keep only the last two that remain.

    A cached page needs the entry it was served with, so the chain is kept; but the list
    grows by one every build, and each one drags its app chunk and data chunk back into
    the published tree. Two is enough for a browser that loaded the previous build.
    """
    entries_path = os.path.join(ROOT, "entries.json")
    if True:
        # retired (main, 16:27): nothing resolves through entries.json any more, so trimming it
        # would keep a stale pointer alive. It is left in place untouched for whoever still reads
        # it by hand, and this tool neither reads nor rewrites it.
        return
    try:
        ent = json.loads(read(entries_path))
    except Exception as exc:
        print("entries      not trimmed: %s" % exc)
        return
    old = ent.get("fallbacks", [])
    have = [f for f in old if os.path.exists(os.path.join(ASSETS, f))]
    keep_fb = have[-2:]
    if keep_fb != old:
        ent["fallbacks"] = keep_fb
        if not dry:
            write(entries_path, json.dumps(ent))
        print("entries      fallbacks %d -> %d, %d named a file that is gone (%s)"
              % (len(old), len(keep_fb), len([f for f in old if f not in have]),
                 "dry run" if dry else "written"))


def path_join(*a):
    return os.path.join(*a)


def prune_stale(dry):
    """Delete build output the current build does not point at.

    Pages publishes the whole tree, so every chunk and shard a past build left behind is
    still served and still counted against the 1 GB cap. The tree refills at roughly 23 MB
    a build, so removing them by hand buys one deploy and the next build fills it again.

    Reachability is followed to a fixed point, because the app imports some chunks lazily:
    the entry names the app chunk without an extension, the app chunk imports an image
    bundle, and that bundle imports further chunks. Anything named by a reachable file,
    with or without its extension, is kept. A file is removed only when its name appears
    nowhere in the reachable set, so the failure mode is keeping too much, never deleting
    something the app loads.
    """
    # 0. the named keep-list, which reachability can never produce.
    # The fallback set exists precisely because nothing reachable names it: a client
    # holding an older page imports those files and no current build references them.
    # A keep-set computed from the register's window therefore CANNOT contain them, and
    # on 11 Dec 2026 a prune built that way deleted all three (9a7253b, restored f73080e).
    # So this list is a hard input: absent or empty, the prune refuses rather than
    # proceeding with reachability alone.
    kl_path = os.path.join(ROOT, "keep-list.txt")
    if not os.path.exists(kl_path):
        print("prune        REFUSED: keep-list.txt is absent, so the fallback set cannot be protected")
        return -1, 0
    named = []
    for line in read(kl_path).splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            named.append(line)
    if not named:
        print("prune        REFUSED: keep-list.txt names nothing, so the fallback set cannot be protected")
        return -1, 0
    missing = [n for n in named if not os.path.exists(os.path.join(ROOT, n))]
    if missing:
        print("prune        REFUSED: keep-list names files that are not on disk: %s" % ", ".join(missing))
        return -1, 0
    print("prune        keep-list protects %d named file(s): %s"
          % (len(named), ", ".join(os.path.basename(n) for n in named)))

    roots = [os.path.join(ROOT, rel) for rel in ("index.html", "meta.json", ".packkeep.json",
                                                 "entries.json")]
    keep, seen = set(), set()
    for path in roots:
        if os.path.exists(path):
            keep |= set(re.findall(r"[A-Za-z0-9_.\-]+", read(path)))
    for _ in range(8):
        frontier = [n for n in keep if n not in seen]
        if not frontier:
            break
        for name in frontier:
            seen.add(name)
            for cand in (name, name + ".js", name + ".bin"):
                for base in (ROOT, ASSETS):
                    path = os.path.join(base, cand)
                    if os.path.isfile(path):
                        try:
                            keep |= set(re.findall(r"[A-Za-z0-9_.\-]+", read(path)))
                        except Exception:
                            pass
    pattern = re.compile("|".join("(?:%s)" % p for p in BUILD_NAME_PATTERNS))
    stale = []
    for base in (ROOT, ASSETS):
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            if not pattern.fullmatch(name) or name in keep:
                continue
            if os.path.relpath(path_join(base, name), ROOT).replace(os.sep, "/") in named:
                continue
            if name.rsplit(".", 1)[0] in keep:
                continue
            path = os.path.join(base, name)
            if os.path.isfile(path):
                stale.append((path, os.path.getsize(path)))
    freed = sum(sz for _, sz in stale)
    print("prune        %d stale build files, %.1f MB (%s)"
          % (len(stale), freed / 1e6, "dry run" if dry else "removing"))
    for path, _ in sorted(stale)[:6]:
        print("             %s" % os.path.relpath(path, ROOT))
    if len(stale) > 6:
        print("             ... and %d more" % (len(stale) - 6))
    if not dry:
        for path, _ in stale:
            os.remove(path)
    return len(stale), freed


# 7. item-text markers. The build-side refusal for these lived only in a temp script
# (/tmp/build/z230.py) and the next build through this tool would have had no refusal in it.
# A marker that reaches a served item is a build note printed to a student, so the count must
# be zero, per marker, on every item payload the app loads - and again off the served URL,
# because the failure this guards is a build that passes locally and ships something else.
ITEM_MARKERS = ("Holds:", "Fails because:", "Fails:", "Objective:",
                "Reasoning moved out", "Current guidance checked")
SITE = "https://mtarekm.github.io/hematologyacademy/"


def payload_names(html):
    """Every item payload index.html loads, in the order it names them."""
    out = []
    for pat in (r"(step1-[0-9a-f]+\.js)", r"(s2data-[0-9a-f]+\.js)"):
        m = re.search(pat, html)
        if m:
            out.append(m.group(1))
    return out


def payload_items(text):
    """The item array carried by a payload chunk, whatever its global is called."""
    for needle in ("window.__UGDATA", "window.__S2DATA"):
        i = text.find(needle)
        if i >= 0:
            j = text.find("=", i) + 1
            return json.JSONDecoder().raw_decode(text[j:])[0]
    return []


def marker_counts(items):
    counts = dict((m, 0) for m in ITEM_MARKERS)

    def walk(v):
        if isinstance(v, str):
            for m in ITEM_MARKERS:
                counts[m] += v.count(m)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    for it in items:
        walk(it)
    return counts


def item_marker_gate(label, items):
    ok = True
    counts = marker_counts(items)
    for m in ITEM_MARKERS:
        print("item marker  %-10s %-24s %d (expected 0)" % (label, m, counts[m]))
        if counts[m]:
            ok = fail("%s carries %r %d time(s) across %d items" % (label, m, counts[m], len(items)))
    print("item marker  %-10s %d items scanned" % (label, len(items)))
    return ok


def served_item_marker_gate():
    """The same counts, read off the served bytes. A local pass proves nothing about what ships."""
    import urllib.request
    try:
        html = urllib.request.urlopen(SITE + "index.html", timeout=60).read().decode("utf-8", "replace")
    except Exception as exc:
        return fail("served item markers could not read the served index.html: %s" % exc)
    ok = True
    names = payload_names(html)
    if not names:
        return fail("served index.html names no item payload")
    for name in names:
        try:
            text = urllib.request.urlopen(SITE + name, timeout=180).read().decode("utf-8", "replace")
        except Exception as exc:
            ok = fail("served item markers could not read %s: %s" % (name, exc))
            continue
        ok = item_marker_gate("served:" + name, payload_items(text)) and ok
    return ok


def graph_audit():
    """Every name the page actually loads must hold the bytes its name claims.

    Scoped to the LIVE GRAPH, not the folder. Ten unreferenced hashed files in
    assets/ have names that do not match their bytes (App-137a1935, App-67ed0f97,
    App-f57766b8, App-ac2114cf, App-f9c5d7b6, index-5541d270, index-7193ae56,
    index-916302ab, index-a983a2bb, index-d498fe50, index-fd084b0e, and the mangled
    ashindex-7193ae56 at the time of writing), so a folder-wide refusal could never
    pass and would be switched off within a day. A defect in something we serve is a
    refusal; a leftover in a folder is a cleaning job. The two must not print the same
    word, so leftovers print PRUNABLE with their name, claimed name and real md5.
    """
    ok = True
    html = read(os.path.join(ROOT, "index.html"))
    seeds = set(re.findall(r'(?:src|href)="\.?/?([A-Za-z0-9._-]+\.(?:js|css))"', html))
    seeds |= set(re.findall(r'ha-entry"\s+content="\.?/?([^"]+)"', html))
    seen, queue, dangling = set(), list(seeds), []
    while queue:
        f = os.path.normpath(queue.pop())
        if f in seen:
            continue
        seen.add(f)
        path = os.path.join(ROOT, f)
        if not os.path.exists(path):
            dangling.append(f)
            continue
        for ref in re.findall(r'"(\./[A-Za-z0-9._-]+\.(?:js|css))"', read(path)):
            queue.append(os.path.normpath(os.path.join(os.path.dirname(f), ref)))
    if dangling:
        ok = fail("live graph references files that are not on disk: %s" % ", ".join(sorted(dangling)))
    named = 0
    for f in sorted(seen):
        path = os.path.join(ROOT, f)
        if not os.path.exists(path):
            continue
        m = re.match(r'^(.*?)-([a-f0-9]{8})\.(js|css)$', os.path.basename(f))
        if not m:
            continue
        named += 1
        got = md5(path)
        if got[:8] != m.group(2):
            ok = fail("REFUSED: %s is loaded by the page and holds md5 %s, so its name must be %s-%s%s"
                      % (f, got, m.group(1), got[:8], os.path.splitext(f)[1]))
    print("graph        %d files loaded, %d content-hashed, %s"
          % (len(seen), named, "all matching their md5" if ok else "MISMATCH ABOVE"))
    leftovers = []
    for base in (ROOT, ASSETS):
        for name in sorted(os.listdir(base)):
            rel = os.path.relpath(os.path.join(base, name), ROOT)
            if rel in seen or not os.path.isfile(os.path.join(base, name)):
                continue
            m = re.match(r'^(.*?)-([a-f0-9]{8})\.(js|css)$', name)
            if not m:
                continue
            got = md5(os.path.join(base, name))
            if got[:8] != m.group(2):
                leftovers.append((rel, m.group(2), got))
    for rel, claimed, got in leftovers:
        print("PRUNABLE     %s claims %s, holds %s - not loaded by the page, prune it"
              % (rel, claimed, got))
    print("prunable     %d unreferenced file%s whose name does not match its bytes"
          % (len(leftovers), "" if len(leftovers) == 1 else "s"))
    return ok


RETIRED = (
    "deploy.py belongs to the earlier pipeline and is retired. It is not run by the live "
    "deploy lane, and its invariant 1 (chunk filename = first 8 hex of md5) does not describe "
    "the tree that ships. The live lane names chunks app-<first 16 hex of sha256> and entries "
    "entry-<first 16 hex of sha256>, and points index.html at the new entry. Running this "
    "script against today's tree would rename live assets, so it refuses to run at all."
)


def main():
    raise SystemExit("deploy.py is retired: " + RETIRED)
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True, help="build id, e.g. ugx-2026-12-07z22")
    ap.add_argument("--check", action="store_true", help="assert only, write nothing")
    ap.add_argument("--no-prune", action="store_true",
                    help="keep stale build output instead of removing it")
    ap.add_argument("--served", action="store_true",
                    help="also read the item payloads off the served site and check them there")
    args = ap.parse_args()

    ok = True

    # 0. the draw dedupe, before anything is written
    if not draw_dedupe_gate():
        print("RESULT       FAILED")
        return 1

    # 0a. the keep-list must exist before anything can be pruned (checked inside prune_stale)
    # 0b. every name the page loads must hold the bytes it claims (live graph only)
    if not graph_audit():
        print("RESULT       FAILED")
        return 1

    # every lazily-loaded chunk must keep the exported FORM it had when served
    _new_app = None
    try:
        _new_app = app_chunk_from_entry(current_entry()[0])
    except SystemExit:
        _new_app = None
    if _new_app:
        # The previously served app chunk, under either spelling: App-<hash>
        # or the tool's own app-<hash>. Without the second pattern this check
        # would quietly do nothing from the next build onwards - a guard that
        # degrades to no guard is worse than no guard.
        served_apps = [n for n in sorted(os.listdir(ASSETS))
                       if n != _new_app and re.match(r'^(?:App|app)-[A-Za-z0-9_-]+\.js$', n)
                       and os.path.exists(os.path.join(ASSETS, n))]
        served_apps.sort(key=lambda n: os.path.getmtime(os.path.join(ASSETS, n)), reverse=True)
        new_forms = {n.split('-')[0]: (n, export_form(os.path.join(ASSETS, n)))
                     for n in lazy_refs(_new_app) if os.path.exists(os.path.join(ASSETS, n))}
        for served_app in served_apps[:1]:
            for n in lazy_refs(served_app):
                stem = n.split('-')[0]
                if stem in new_forms and os.path.exists(os.path.join(ASSETS, n)):
                    new_name, new_form = new_forms[stem]
                    old_form = export_form(os.path.join(ASSETS, n))
                    if old_form != new_form and 'unknown' not in (old_form, new_form):
                        fail("lazy chunk %s exports a %s, but the served %s exported a %s. "
                             "A constant where a function was is a retry that can never fire."
                             % (new_name, new_form, n, old_form))
                    else:
                        print("export form  %s is %s (served %s was %s)" % (new_name, new_form, n, old_form))

    trim_entries(args.check)
    entry_name, entries = current_entry()
    old_app = app_chunk_from_entry(entry_name)
    old_path = os.path.join(ASSETS, old_app)
    digest = md5(old_path)
    want = "App-%s.js" % digest[:8]
    _m = re.search(r"-([0-9a-f]{8})\.js$", old_app)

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

    # 1. content-addressed name: a mismatch is a REFUSAL, never a repair.
    # This used to copy the chunk to a name matching its bytes and re-point every
    # importer. That rewrites the entry, which changes the entry's bytes, which
    # renames the entry in the same run - and the re-pointed chunk still imports the
    # previous entry while index.html loads the new one: the z124 two-React fault,
    # raised by the guard that exists to prevent it (seen at 14:06 on this tree).
    # A guard that repairs the thing it guards is not a guard. The fix belongs at
    # source: rebuild the chunk under a name derived from its new bytes.
    # The md5 rule can only be applied to a chunk whose name carries an md5.
    # A build tool that hashes with base64 (app-B57fsAvO.js) names its output
    # from a hash we cannot recompute here, so the honest check is: an
    # md5-shaped name must match its bytes, and any other name must at least be
    # the chunk the entry actually loads - which app_chunk_from_entry() has
    # already established, and which the graph audit re-checks for every file.
    if _m and _m.group(1) == digest[:8]:
        print("name         %s matches its md5 %s" % (old_app, digest[:8]))
    elif _m:
        ok = fail(
            "REFUSED: %s carries an md5-shaped name that does not match its bytes "
            "(md5 %s, name claims %s). The live chunk was overwritten in place, or the "
            "name was invented. Rebuild the chunk from source under a name derived from "
            "its bytes and repoint the pointer, the entry and index.html in one commit. "
            "This tool will not rename it for you." % (old_app, digest, _m.group(1))
        )
    else:
        print("name         %s is a tool-hashed name, not md5-verifiable here; "
              "it is the chunk the entry loads and the graph audit resolves it" % old_app)

    # 1b. content-address the entry, so a new build never reuses a cached entry URL.
    # The entry and the app chunk import each other, so a true content hash of both
    # is a hash cycle that has no fixed point. Instead: name the entry after the
    # bytes it has now, then re-point the app chunk's import of it and give the
    # chunk its own content-addressed name. The old entry keeps the old chunk, and
    # the old chunk keeps importing the old entry, so a cached page still loads one
    # React and one app; the new pair is self-consistent too.
    # The entry name is a hash of the entry's own code plus the app chunk's bytes,
    # with both cross-references replaced by a placeholder, so the build and the
    # check compute the same value whatever the final names are, and the name moves
    # whenever either the entry code or the app bytes move.
    entry_path = os.path.join(ASSETS, entry_name)
    entry_text_now = read(entry_path)
    app_text_now = read(os.path.join(ASSETS, old_app))
    p_app = hashlib.md5(app_text_now.replace(entry_name, "index-PLACEHOLDER.js").encode()).hexdigest()
    p_entry = hashlib.md5((entry_text_now.replace(old_app, "App-PLACEHOLDER.js") + "|" + p_app).encode()).hexdigest()
    new_entry = "index-%s.js" % p_entry[:8]
    # If the entry's own name is already the md5 of the bytes we serve, it is
    # content-addressed by the same rule as the app chunk and there is nothing to
    # derive: the placeholder transform above assumes the app chunk imports the
    # entry by name, and with a stable pointer it does not, so the transform would
    # propose a rename of a correctly-named file. Refuse to act on that premise.
    _raw_entry = md5(entry_path)
    if entry_name == "index-%s.js" % _raw_entry[:8]:
        print("entry name   already content-addressed: %s is md5 %s" % (entry_name, _raw_entry))
        new_entry = entry_name
    # The entry's file name is the build tool's hash of the module graph, not a digest of the
    # bytes we serve: index-5541d270.js has raw md5 d5796989 and deploy's own transform gives
    # 30d813d2, so this tool can never reproduce it. Asserting equality asserted something no
    # tool guarantees. The load-bearing question is the one below instead: the file index.html
    # references exists on disk, and it pulls the app chunk we just checked.
    if not os.path.exists(entry_path):
        ok = fail("index.html references %s, which is not on disk" % entry_name)
    # The app chunk no longer imports the entry by its hashed name: it imports a
    # stable pointer, and the pointer names the entry. A pointer's name must never
    # be content-hashed, because the app chunk and the entry name each other and a
    # hash on either side is a cycle with no fixed point - which is what produced
    # the 33-byte in-place shim. So resolve the edge and refuse if it is broken.
    pointer = os.path.join(ASSETS, "entry.js")
    if not entry_name in app_text_now:
        if not os.path.exists(pointer):
            ok = fail("app chunk %s imports no entry name and there is no pointer %s"
                      % (old_app, os.path.relpath(pointer, ROOT)))
        ptr = read(pointer)
        if entry_name not in ptr:
            ok = fail("REFUSED: pointer %s does not name the entry index.html references (%s)"
                      % (os.path.relpath(pointer, ROOT), entry_name))
        print("pointer      %s -> %s  (the app chunk imports the pointer, not the entry)"
              % (os.path.relpath(pointer, ROOT), entry_name))
    print("entry name   %s is the build tool's hash, not reproducible here (raw md5 %s); "
          "exists on disk and is imported by %s" % (entry_name, md5(entry_path), old_app))
    if new_entry == entry_name:
        print("entry name   already content-addressed (%s)" % entry_name)
    else:
        ok = fail(
            "REFUSED: this tool's transform would rename the entry %s -> %s and mint "
            "another app chunk. That is the repair-by-rename this tool no longer does; "
            "the entry is named from the bytes we serve and a rename is a source change."
            % (entry_name, new_entry)
        )
    if False:
        new_entry_path = os.path.join(ASSETS, new_entry)
        old_app_path = os.path.join(ASSETS, old_app)
        app_text = app_text_now
        n = app_text.count(entry_name)
        if n == 0:
            ok = fail("app chunk %s does not import the entry %s" % (old_app, entry_name))
        app_final = app_text.replace(entry_name, new_entry)
        tmp_path = os.path.join(ROOT, ".tmp-app.js")
        write(tmp_path, app_final)
        app_digest2 = md5(tmp_path)
        app_new = "App-%s.js" % app_digest2[:8]
        shutil.copyfile(tmp_path, os.path.join(ASSETS, app_new))
        os.remove(tmp_path)
        print("entry copy   %s -> %s (old file kept for cached pages)" % (entry_name, new_entry))
        if app_new != old_app:
            print("copied       %s -> %s (entry import re-pointed, %d reference%s)" % (old_app, app_new, n, "" if n == 1 else "s"))
            ck = os.path.join(ROOT, ".chunkkeep.json")
            if os.path.exists(ck):
                keep = json.loads(read(ck))
                if app_new not in keep:
                    keep.append(app_new)
                    write(ck, json.dumps(keep))
                    print("chunkkeep    + %s" % app_new)
        else:
            print("copied       %s (entry import re-pointed in place, %d reference%s)" % (app_new, n, "" if n == 1 else "s"))
        write(new_entry_path, read(entry_path).replace(old_app, app_new))
        html_path = os.path.join(ROOT, "index.html")
        html_now = read(html_path)
        hn = html_now.count(entry_name)
        write(html_path, html_now.replace(entry_name, new_entry))
        print("re-pointed   index.html (%d reference%s) -> %s" % (hn, "" if hn == 1 else "s", new_entry))
        if hn == 0:
            ok = fail("index.html did not reference the entry %s" % entry_name)
        entries["current"] = new_entry
        fb = entries.get("fallbacks", [])
        if entry_name not in fb:
            fb.insert(0, entry_name)
        entries["fallbacks"] = fb
        write(os.path.join(ROOT, "entries.json"), json.dumps(entries))
        print("entries.json current %s, fallbacks %d" % (new_entry, len(fb)))
        entry_name = new_entry
        old_app = app_new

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
    # A fallback is a net only if it is whole. The old check asked whether the file existed, which is a
    # narrower question than whether a document that names it can still load: two of twenty-eight fallbacks
    # pointed at app chunks that were absent, and the check called them fine. Resolve each fallback's own
    # imports too. A name in dev/known-holes.json is printed as a recorded hole rather than failing the
    # build, because those holes cannot be repaired; anything new fails.
    holes = {}
    try:
        holes = json.loads(read(os.path.join(ROOT, "dev", "known-holes.json"))).get("entries", {})
    except Exception:
        holes = {}
    for name in [entry_name] + entries.get("fallbacks", []):
        p = os.path.join(ASSETS, name)
        if not os.path.exists(p):
            ok = fail("entries.json names missing asset %s" % name)
            continue
        for chunk in sorted(set(ASSET_RE.findall(read(p)))):
            if os.path.exists(os.path.join(ASSETS, chunk)):
                continue
            if chunk in holes.get(name, []):
                print("KNOWN HOLE   %s -> %s (recorded in dev/known-holes.json, unrecoverable)" % (name, chunk))
            else:
                ok = fail("fallback entry %s imports missing chunk %s" % (name, chunk))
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

    # 3b. the reload check compares build ids, so every build must stamp its id in
    # two places: the ha-build meta in index.html (what the loaded page believes it
    # is) and version.json (what the site says is current). A build that writes
    # build.json alone is a build no open page can notice, which is how z136 and
    # z137 shipped without a reload signal.
    if not args.check:
        hp = os.path.join(ROOT, "index.html")
        hnew, hn = re.subn(r'(<meta name="ha-build" content=")[^"]*(")',
                           lambda mo: mo.group(1) + args.build + mo.group(2), read(hp))
        if hn != 1:
            ok = fail("index.html carries %d ha-build meta tags, expected exactly 1" % hn)
        else:
            write(hp, hnew)
            write(os.path.join(ROOT, "version.json"),
                  json.dumps({"build": args.build, "entry": "assets/%s" % html_entry(read(hp)), "at": stamp["at"]},
                             separators=(",", ":")))
            print("ha-build     index.html and version.json stamped %s" % args.build)

    # the witness check, in --check mode too: version.json must name the entry index.html loads
    _he = html_entry(read(os.path.join(ROOT, "index.html")))
    _ve = json.loads(read(os.path.join(ROOT, "version.json"))).get("entry", "")
    print("entry loaded by index.html  %s" % _he)
    print("entry named by version.json %s" % _ve)
    if _ve != "assets/%s" % _he:
        ok = fail("version.json names %s but index.html loads %s" % (_ve, _he))
    else:
        print("version.json entry matches index.html entry: yes")

    app_now = app_chunk_from_entry(entry_name)
    app_digest = md5(os.path.join(ASSETS, app_now))
    print("final app    %s  md5 %s" % (app_now, app_digest))
    print("build.json   %s" % json.dumps(stamp))
    print("index.html   md5 %s" % md5(os.path.join(ROOT, "index.html")))
    if app_now != "App-%s.js" % app_digest[:8]:
        ok = fail("app chunk %s is not named for its md5 %s" % (app_now, app_digest))

    # 1d. the app chunk must end up with the entry index.html loads. A build that
    # renames the entry and leaves the app importing the previous one puts two
    # copies of React in one page, and React throws #321 (invalid hook call) on the
    # first hook. This is the check that would have caught z124 before a student saw it.
    app_text = read(os.path.join(ASSETS, app_now))
    # 1e. the footer build label is the third artifact that names the build, after
    # version.json and the ha-build meta. It was a hardcoded literal for five builds
    # ("Build z198") while version.json moved on, so the site told every reader it was
    # older than it was. It is stamped from the same value at pack time and must agree.
    # RETIRED 11 Dec 2026 (main, 15:09). This checked that the app chunk carried a
    # "Build zNNN" footer label, on the theory that the footer was a third artifact
    # naming the build after version.json and the ha-build meta. It has never passed:
    # the served z296 chunk carries no such label - the only "Build" in it is the word
    # in an item stem - so the check was red on every tree it ever ran against and
    # would have been distrusted the day it went red for a real reason. A build label
    # belongs in the publication register, which records build, time, commit and every
    # chunk with its sha; a footer in a chunk would be a second record of one fact that
    # could disagree with the first. Do not add it back. If a debug label is ever
    # wanted in the chunk, it is its own change, with its own name change and its own push.
    print("footer       ABSENT BY DECISION: no build label is stamped in the app chunk; "
          "the build id lives in version.json, the ha-build meta, sw.js and the register")
    imp = re.search(r'from"\./(index-[0-9a-f]+\.js)"', app_text)
    if not imp:
        print("app/entry    %s imports no entry chunk (not checked)" % app_now)
    else:
        imp_name = imp.group(1)
        imp_path = os.path.join(ASSETS, imp_name)
        stub_ok = False
        if os.path.exists(imp_path) and os.path.getsize(imp_path) < 500:
            stub_ok = ('export * from "./%s"' % entry_name) in read(imp_path)
        print("app/entry    %s imports %s, index.html loads %s%s" % (
            app_now, imp_name, entry_name, " (stub re-export)" if stub_ok else ""))
        if imp_name != entry_name and not stub_ok:
            ok = fail("%s imports %s but index.html loads %s: two copies of React in one page, "
                      "and React throws #321 on the first hook call. This is the z124 fault "
                      "(commit 6febf74, 2026-12-08 11:12:44): the entry was renamed and the app chunk "
                      "kept importing the previous entry, and every build since inherited it. "
                      "Re-point the app chunk's import at %s before deploying."
                      % (app_now, imp_name, entry_name, entry_name))
    # 1b. a data payload chunk named in index.html is named for its md5.
    # The bank swap is one line in index.html pointing at a name, so a name that
    # does not match its bytes is a served bank nobody hashed.
    data_chunks = re.findall(r'src="\./((?:step1|registry)-[0-9a-f]+\.js)"', read(os.path.join(ROOT, "index.html")))
    if not data_chunks:
        print("data chunk   none named in index.html")
    for name in data_chunks:
        dpath = os.path.join(ROOT, name)
        if not os.path.exists(dpath):
            ok = fail("index.html loads %s, which is not in the repo" % name)
            continue
        ddigest = md5(dpath)
        print("data chunk   %s  md5 %s  %d bytes" % (name, ddigest, os.path.getsize(dpath)))
        if not name.endswith("-%s.js" % ddigest[:8]):
            ok = fail("data chunk %s is not named for its md5 %s" % (name, ddigest))

    # 1c. the registry and the bank it describes must agree. They are generated in
    # one step, but they are two files, and a deploy can ship one without the other.
    step1 = [n for n in data_chunks if n.startswith("step1-")]
    regs = [n for n in data_chunks if n.startswith("registry-")]
    if step1 and regs:
        try:
            bank_text = read(os.path.join(ROOT, step1[0]))
            bank_items = json.loads(bank_text[bank_text.find("["):bank_text.rfind("]") + 1])
            reg_text = read(os.path.join(ROOT, regs[0]))
            reg = json.loads(reg_text[reg_text.find("=") + 1:])
            reg_items = sum(b.get("items", 0) for b in (reg.get("banks") or {}).values())
            print("registry/bank %d items in the registry, %d in %s" % (reg_items, len(bank_items), step1[0]))
            if reg_items != len(bank_items):
                ok = fail("the registry claims %d items and %s holds %d" % (reg_items, step1[0], len(bank_items)))
        except Exception as e:
            ok = fail("could not compare the registry with the bank: %s" % e)
    elif regs and not step1:
        print("registry     %s is named but no step1 bank is" % regs[0])

    # 4. key spread per chapter, every bank, every build. Informational: a skewed
    # chapter is content work, not a broken deploy, so it prints and never fails the
    # build. dev/key_spread.py --strict turns it into an exit code for CI.
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "dev", "key_spread.py")],
                           capture_output=True, text=True, timeout=240)
        for line in (r.stdout or "").strip().splitlines():
            t = line.strip()
            if t.endswith("chapters") or "SKEW" in t or t.startswith("chapters flagged"):
                print("key spread   " + t)
        if r.returncode != 0:
            tail = (r.stderr or "").strip().splitlines()
            print("key spread   could not run: %s" % (tail[-1] if tail else "exit %d" % r.returncode))
    except Exception as e:
        print("key spread   could not run: %s" % e)

    # 5. the hand patches this build relies on, counted in the final chunk.
    # A content-hashed chunk means the app was regenerated, and a regeneration can
    # quietly undo a byte patch: the deploy then serves a build that lost a fix
    # nobody would notice until a student hit it. Every marker is printed with the
    # count it saw, so a clean path shows its numbers instead of its silence.
    markers_path = os.path.join(ROOT, "dev", "patch-markers.json")
    if not os.path.exists(markers_path):
        print("markers      none declared (dev/patch-markers.json absent)")
    else:
        try:
            marker_list = json.loads(read(markers_path)).get("markers", [])
        except Exception as exc:
            marker_list = []
            ok = fail("dev/patch-markers.json is unreadable: %s" % exc)
        marker_chunk = read(os.path.join(ASSETS, app_chunk_from_entry(entry_name)))
        for mk in marker_list:
            n = marker_chunk.count(mk["pattern"])
            want = mk.get("expect", 1)
            print("marker       %-38s %d (expected %d)" % (mk["label"], n, want))
            if n != want:
                ok = fail("patch marker %r appears %d time(s), expected %d" % (mk["label"], n, want))

    # 6. stale build output, so the tree does not refill past the cap again.
    if args.no_prune:
        print("prune        skipped (--no-prune)")
    else:
        # a refusal is a failure of the run, not a zero: -1 means the keep-list could
        # not protect the fallback set, and a deploy that prints REFUSED and then says
        # RESULT OK is the guard degrading into a log line.
        _n, _freed = prune_stale(args.check)
        if _n < 0:
            ok = fail("the prune refused: the keep-list is absent or empty, so the "
                      "fallback set is unprotected")

    # 7. item-text markers, local payloads, then the same counts off the served site.
    html = read(os.path.join(ROOT, "index.html"))
    for name in payload_names(html):
        ok = item_marker_gate(name, payload_items(read(os.path.join(ROOT, name)))) and ok
    if args.served:
        ok = served_item_marker_gate() and ok

    print("RESULT       " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
