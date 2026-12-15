#!/usr/bin/env python3
"""assert_downloads: every lecture record must have a print and a deck behind it.

WHY. At z686 the store held 431 records and 419 prints, so twelve lectures read as available
in the catalogue and had nothing to download, and nothing in the publish path noticed. The
downloads lane's verify_invariant.py is the same check on its side; this is the served-copy
version, so a publish can run it and fail on the same line.

WHAT IT COUNTS. Records in data/lectures, then for each record key whether a dl: part exists
named <key>.pdf or md-<key>.pdf for the print, and <key>.pptx or md-<key>.pptx for the deck
(twenty-two older records carry their files under md-<key>, which is the resolver's first
branch, so both names count as the record's own file). Prints and decks are counted
separately, missing ones are named, and any dl: part with no record key at all is listed as an
orphan - a served file nothing can reach.

USAGE
  python3 _dev/assert_downloads.py [--expect-build z687]
EXIT
  0 every record has its print and deck; 1 the invariant is broken; 2 the store could not be read.
"""
import argparse, base64, gzip, hashlib, json, os, sys, time, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open(os.environ.get('HAP_CONTENT_KEY', '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')).read().strip())
BASE = os.environ.get('HAP_ORIGIN', 'https://mtarekm.github.io/hematologyacademy/')
ap = argparse.ArgumentParser()
ap.add_argument('--expect-build', default=None)
a = ap.parse_args()
cb = '?cb=%d' % int(time.time() * 1000)

def get(p):
    with urllib.request.urlopen(BASE + p + cb, timeout=60) as r:
        return r.read()

ver = json.loads(get('version.json'))
build = ver.get('build')
if a.expect_build and build != a.expect_build:
    print('VERDICT: FAIL - origin serves %s, expected %s' % (build, a.expect_build)); sys.exit(1)
meta = json.loads(get('meta.json'))
parts = [f for f in meta['files'] if f['k'] == 'l']
if not parts:
    print('VERDICT: NO RESULT - no l part served'); sys.exit(2)
blob = b''
for p in parts:
    raw = get(p['n'])
    if hashlib.sha256(raw).hexdigest() != p['h']:
        print('VERDICT: FAIL - served l part %s does not hash to its record' % p['n']); sys.exit(1)
    blob += AESGCM(KEY).decrypt(base64.b64decode(p['iv']), raw, None)
doc = json.loads(gzip.decompress(blob).decode())
recs = doc['data/lectures']['LECTURES']
dls = {f['k'][3:] for f in meta['files'] if f['k'].startswith('dl:')}
keys = [r['key'] for r in recs]
miss_p, miss_d = [], []
for k in keys:
    if not (k + '.pdf' in dls or 'md-' + k + '.pdf' in dls):
        miss_p.append(k)
    if not (k + '.pptx' in dls or 'md-' + k + '.pptx' in dls):
        miss_d.append(k)
named = set()
for k in keys:
    for cand in (k + '.pdf', k + '.pptx', 'md-' + k + '.pdf', 'md-' + k + '.pptx'):
        named.add(cand)
orphans = sorted(d for d in dls if d not in named)
print('INVARIANT %s | build %s | records %d | prints %d | decks %d | missing print %d | missing deck %d'
      % ('HOLDS' if not miss_p and not miss_d else 'BROKEN', build, len(keys),
         len(keys) - len(miss_p), len(keys) - len(miss_d), len(miss_p), len(miss_d)))
if miss_p:
    print('  missing print: %s' % ', '.join(miss_p[:20]))
if miss_d:
    print('  missing deck:  %s' % ', '.join(miss_d[:20]))
print('  dl: parts with no record key (served, unreachable): %d' % len(orphans))
if miss_p or miss_d:
    print('VERDICT: FAIL - the record set has landed without its files'); sys.exit(1)
print('VERDICT: PASS - every record has a print and a deck')
