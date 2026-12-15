#!/usr/bin/env python3
"""check_bootmap: the import map's entry value must be the entry the page names, and both must exist.

WHY. At z695 the page named assets/entry-810fe957.js in its ha-entry meta and the import map still
mapped the stable key to ./assets/entry-4a2529d0.js, the previous chunk. Both files were served and
both were correct: 75,004 bytes each, name-hash matching. The site did not boot. Every byte check
passed because the files the page named were there; nothing looked at whether the mapping between
two names still pointed at the same file.

The shell waited for a startup the page no longer named, and a signed-out browser showed "Still
loading" with exactly one resource fetched: the stylesheet.

WHAT IT ASSERTS
  1. index.html carries exactly one ha-entry meta and exactly one import map.
  2. the import map's value for the stable key equals './' + the ha-entry path.
  3. both files exist in the tree, and the entry hashes to its own name when the name carries a hash.

USAGE  python3 _dev/check_bootmap.py [--root /downloads/z299]
EXIT 0 consistent; 1 inconsistent; 2 the page could not be read
"""
import argparse, hashlib, json, os, re, sys

META = re.compile(r'<meta\s+name="ha-entry"\s+content="([^"]+)"')
MAP = re.compile(r'<script type="importmap">(.*?)</script>', re.S)

ap = argparse.ArgumentParser()
ap.add_argument('--root', default='/downloads/z299')
a = ap.parse_args()
hp = os.path.join(a.root, 'index.html')
html = open(hp, encoding='utf-8').read()

metas = META.findall(html)
maps = MAP.findall(html)
if len(metas) != 1 or len(maps) != 1:
    print('NO RESULT - %d ha-entry meta(s) and %d import map(s); cannot check' % (len(metas), len(maps)))
    sys.exit(2)
entry = metas[0]
try:
    doc = json.loads(maps[0])
except Exception as e:
    print('FAIL - the import map does not parse: %s' % e)
    sys.exit(1)
vals = list((doc.get('imports') or {}).values())
print('ha-entry        %s' % entry)
print('import map      %s' % json.dumps(doc.get('imports'), separators=(',', ':')))

ok = True
for v in vals:
    if v != entry:
        print('MISMATCH        the import map points at %s, the page names %s' % (v, entry))
        ok = False
if not vals:
    print('NO RESULT - the import map names no value')
    sys.exit(2)

for path in {entry.lstrip('./')} | {v.lstrip('./') for v in vals}:
    fp = os.path.join(a.root, path)
    if not os.path.exists(fp):
        print('MISSING         %s is named and is not in the tree' % path)
        ok = False
        continue
    raw = open(fp, 'rb').read()
    name = os.path.basename(path)
    m = re.match(r'^entry-([0-9a-f]{8,16})\.js$', name)
    if m:
        h = hashlib.sha256(raw).hexdigest()
        if not h.startswith(m.group(1)):
            print('MISMATCH        %s does not hash to its name (sha256 %s)' % (path, h[:16]))
            ok = False
    print('present         %-32s %d B' % (path, len(raw)))

print('VERDICT: %s' % ('PASS - the import map and the page name the same entry' if ok
                       else 'FAIL - the page and its import map disagree about which entry boots'))
sys.exit(0 if ok else 1)
