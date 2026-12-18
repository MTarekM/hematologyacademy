#!/usr/bin/env python3
"""Every static import in the files this push publishes must resolve INSIDE the tree.

WHY THIS EXISTS, in the words of the failure it was written for: on 18 December the deploy lane published
a handover pair whose app chunk carried two static imports naming files that were never in the tree -
./index-DgaiAv_d.js, the source lane's own dist name for the entry, and ./vendor-Q3MMG5jO.js, a vendor
the lane measured but never handed over. Both 404. A failed static import kills the module graph, so the
app did not boot for a signed-in student while the landing page still rendered.

The existing import check reads the ORIGIN, so it can only see an origin that is not yet broken - it
refused the NEXT push instead of the one that did the damage. This one reads the tree, so it can refuse
the push that would break the site, whatever the origin is serving.

NAMED EXCEPTION: assets/index-live.js is the entry at a STABLE name - its name does not describe its
bytes, and that is correct, because the app chunk imports it and a content-addressed name would move
under that import. It is in the same exception list as step1-subtopics-*.

usage: check_local_imports.py [--root DIR]
"""
import argparse, os, re, sys

# A built chunk names files it loads in two ways: static import statements, and Vite's __vite__mapDeps
# dependency array, which is a plain list of strings. The 18 December defect lived two levels down in the
# app chunk, reachable only through that array, so both forms are read.
SPEC = re.compile(r'''(?:(?:from|import)\s*)?["'](\.{1,2}/[^"']+\.(?:js|css))["']''')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    a = ap.parse_args()
    html = open(os.path.join(a.root, 'index.html'), encoding='utf-8').read()
    # Only files the browser LOADS: the entry meta, script src, link href, and the import map's targets.
    # A bare specifier inside inline JavaScript is a string the page may compare against, not a file it
    # fetches - the entry-4ce9ba657d8b shim is exactly that, and it 404s by design.
    named = set()
    m = re.search(r'name="ha-entry"\s+content="\./(assets/[A-Za-z0-9_.-]+\.js)"', html)
    if m:
        named.add(m.group(1))
    for attr in re.findall(r'<script[^>]+src="\./(assets/[A-Za-z0-9_.-]+\.js)"', html):
        named.add(attr)
    for attr in re.findall(r'<link[^>]+href="\./(assets/[A-Za-z0-9_.-]+\.(?:js|css))"', html):
        named.add(attr)
    for mp in re.findall(r'"imports"\s*:\s*\{[^}]*\}', html):
        for t in re.findall(r':\s*"\./(assets/[A-Za-z0-9_.-]+\.js)"', mp):
            named.add(t)
    missing_page = [n for n in sorted(named) if not os.path.exists(os.path.join(a.root, n))]
    for n in missing_page:
        print('  MISSING  the page loads %s and it is not in the tree' % n)
    # FOLLOW THE GRAPH, not just the page: the 18 December defect lived in the APP CHUNK's own imports,
    # two levels below index.html, so scanning only the files the page names would have missed it.
    queue = sorted(n for n in named if n.endswith('.js'))
    seen = set()
    checked = bad = 0
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen.add(n)
        p = os.path.join(a.root, n)
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8', errors='replace').read()
        for s in sorted(set(SPEC.findall(text))):
            if s.startswith('../'):
                continue      # a sourcemap or dev path that names a build input, never a served file
            target = os.path.normpath(os.path.join(os.path.dirname(n), s.lstrip('./')))
            checked += 1
            if not os.path.exists(os.path.join(a.root, target)):
                bad += 1
                print('  UNRESOLVED %s imports %s -> %s, which is not in the tree' % (n, s, target))
            elif target.endswith('.js'):
                queue.append(target)
    print('local imports: %d file(s) reached from the page, %d specifier(s) checked, %d unresolved, %d named file(s) missing'
          % (len(named), checked, bad, len(missing_page)))
    if bad or missing_page:
        print('LOCAL IMPORT VERDICT: FAIL - this push would publish a page whose module graph does not resolve')
        return 1
    print('LOCAL IMPORT OK: every static import in the published page resolves inside the tree')
    return 0


if __name__ == '__main__':
    sys.exit(main())
