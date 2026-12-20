#!/usr/bin/env python3
"""check_importmap: the import map key is a constant, and nothing else stands between the app chunk and a 404.

WHY THIS EXISTS, measured 16 December 2026. The served app chunk assets/app-f4a1658d85.js carries one static
import of the name "./entry-4ce9ba657d8b.js". That file does not exist and never will again: the live entry
is assets/entry-f326ab41.js. index.html's inline import map maps that exact sentinel key to the live entry,
and import maps have no fallthrough, so the mapping is the only thing between that import and a 404.

The failure it guards is total rather than partial: a cut that regenerates the import map from the CURRENT
entry name - the obvious way to write that generator - produces a key of entry-f326ab41.js while the app chunk
still imports entry-4ce9ba657d8b.js. Nothing maps, the app's import fails, and the page cannot start.

THE IMPORT MAP KEY IS A CONSTANT, NOT A DERIVED VALUE. Whoever writes or touches that generator: do not
derive it from the entry name.

ONE THING A NAIVE CHECK GETS WRONG, so it is handled here. The chunk imports "./entry-4ce9ba657d8b.js" and
the map key reads "./assets/entry-4ce9ba657d8b.js". Those strings differ today and the site works, because an
import map normalises both the key and the referring specifier to absolute URLs before matching. So this check
resolves both against the document base and compares absolute URLs. Comparing raw strings fails on a working
site.

THREE ASSERTIONS, all on bytes already in the tree:
  1. the sentinel the app chunk imports resolves to a URL that is a KEY in the import map;
  2. that key's value resolves to the entry chunk this build actually serves (version.json entry);
  3. the served entry returns 200 from the origin.

USAGE
  python3 _dev/check_importmap.py [--root /downloads/z299] [--origin https://mtarekm.github.io/hematologyacademy]
EXIT
  0 all three hold; 1 a check failed; 2 the tree did not offer what the check needs (nothing asserted).
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from urllib.parse import urljoin

ap = argparse.ArgumentParser()
ap.add_argument('--root', default='/downloads/z299')
ap.add_argument('--origin', default='https://mtarekm.github.io/hematologyacademy')
a = ap.parse_args()

ROOT = a.root
BASE = a.origin.rstrip('/') + '/'
fails = []

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
version = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))

# the app chunk this page loads: the one the entry module imports
m = re.search(r'"(\./assets/entry-[A-Za-z0-9._-]+\.js)"', html)
entry_ref = m.group(1) if m else None
if not entry_ref:
    print('NO RESULT - index.html names no ./assets/entry-*.js')
    sys.exit(2)
entry_path = entry_ref[2:]
entry_file = os.path.join(ROOT, entry_path)
if not os.path.exists(entry_file):
    print('NO RESULT - the entry %s is not in the tree' % entry_path)
    sys.exit(2)
entry_text = open(entry_file, encoding='utf-8', errors='replace').read()

app_refs = re.findall(r'"(\./app-[A-Za-z0-9._-]+\.js)"', entry_text)
if not app_refs:
    print('NO RESULT - %s imports no ./app-*.js' % entry_path)
    sys.exit(2)
# the import is relative to the entry module's own directory, not to the document root
app_path = os.path.normpath(os.path.join(os.path.dirname(entry_path), app_refs[0][2:]))
app_file = os.path.join(ROOT, app_path)
if not os.path.exists(app_file):
    print('NO RESULT - the app chunk %s is not in the tree' % app_path)
    sys.exit(2)
app_text = open(app_file, encoding='utf-8', errors='replace').read()

# ASSERTION 1 - the sentinel the app chunk imports is a key in the import map
sentinels = sorted(set(re.findall(r'from"(\./entry-[A-Za-z0-9._-]+\.js)"', app_text)))
mm = re.search(r'<script type="importmap">(.*?)</script>', html, re.S)
if not mm:
    print('NO RESULT - index.html carries no inline import map')
    sys.exit(2)
imap = json.loads(mm.group(1))['imports']
keys = {urljoin(BASE, k): k for k in imap}

print('build %s | entry %s | app %s' % (version.get('build'), entry_path, app_path))
print('sentinels the app chunk imports: %s' % (sentinels or 'none'))
print('import map keys: %s' % sorted(imap))
if not sentinels:
    print('NO RESULT - the app chunk imports no ./entry-*.js sentinel, so nothing was asserted')
    sys.exit(2)

app_url = urljoin(BASE, app_path)
for s in sentinels:
    resolved = urljoin(app_url, s)
    if resolved in keys:
        print('  ASSERT 1 PASS  %s resolves to %s, which is a key' % (s, resolved))
    else:
        print('  ASSERT 1 FAIL  %s resolves to %s, which is NOT a key in the import map' % (s, resolved))
        fails.append('sentinel %s has no import map key' % s)
        continue
    # ASSERTION 2 - the key maps to the entry this build serves
    mapped = urljoin(BASE, imap[keys[resolved]])
    wanted = urljoin(BASE, version.get('entry', ''))
    if mapped == wanted:
        print('  ASSERT 2 PASS  %s maps to %s, the entry version.json names' % (keys[resolved], mapped))
    else:
        print('  ASSERT 2 FAIL  %s maps to %s, but version.json names %s' % (keys[resolved], mapped, wanted))
        fails.append('key %s maps to %s not %s' % (keys[resolved], mapped, wanted))

# ASSERTION 3 - the served entry answers 200
try:
    req = urllib.request.Request(urljoin(BASE, version.get('entry', '')) + '?cb=importmap',
                                 headers={'Cache-Control': 'no-cache', 'User-Agent': 'check-importmap'})
    with urllib.request.urlopen(req, timeout=20) as r:
        code = r.status
except Exception as e:  # noqa: BLE001 - the status is the evidence
    code = 'ERR %s' % e
if code == 200:
    print('  ASSERT 3 PASS  %s answers 200' % version.get('entry'))
else:
    print('  ASSERT 3 FAIL  %s answered %s' % (version.get('entry'), code))
    fails.append('served entry answered %s' % code)

print('POPULATION: %d sentinel(s) asserted, %d import map key(s), 3 assertions per sentinel' % (len(sentinels), len(imap)))
if fails:
    print('VERDICT: FAIL - %s' % '; '.join(fails))
    sys.exit(1)
print('VERDICT: PASS - the sentinel the app chunk imports is mapped, maps to the served entry, and that entry answers 200')
