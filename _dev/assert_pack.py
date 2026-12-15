#!/usr/bin/env python3
"""assert_pack: decrypt the SERVED pack and find named after-values by id and field.

WHY. On 15 December 2026 the c:ug-items pack sat at +0 delta while the plaintext s2data chunk
moved 7,750 B. Two copies of one bank diverged and nothing in the publish path noticed. Every
read-back this lane did that evening was written by hand for that publish; this is the same
check as a step, so a publish can run it and a build can fail on it.

WHAT IT DOES. Fetches version.json, meta.json and the named part kinds from the origin with a
cache-buster, decrypts and decompresses them, then asserts a list of (id, field, expected)
claims against the served bytes. Prints how many claims were tested, always, and exits 1 on a
mismatch, 2 on an untested run.

USAGE
  python3 _dev/assert_pack.py --spec claims.json [--kind s] [--expect-build z680]
  python3 _dev/assert_pack.py --spec claims.json --count-kind cards   # print a population

SPEC FORMAT
  {"kind": "s", "list": "LECTURES", "claims": [{"section": "data/imgsbaAsh1", "id": "1039",
    "field": "answer", "value": 0}], "counts": [{"name": "cards with integer answer",
    "where": {"has_int": "answer"}}]}
  A claim may omit "section" when the id is unique across the pack; it may omit "value" to
  only require that the field exists.
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, time, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY_PATH = os.environ.get('HAP_CONTENT_KEY', '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')
BASE = os.environ.get('HAP_ORIGIN', 'https://mtarekm.github.io/hematologyacademy/')

ap = argparse.ArgumentParser()
ap.add_argument('--spec', required=True)
ap.add_argument('--kind', default=None)
ap.add_argument('--expect-build', default=None)
a = ap.parse_args()
spec = json.load(open(a.spec))
kind = a.kind or spec.get('kind', 's')
cb = '?cb=%d' % int(time.time())

def get(p):
    with urllib.request.urlopen(BASE + p + cb, timeout=30) as r:
        return r.read()

ver = json.loads(get('version.json'))
build = ver.get('build')
print('origin build %s entry %s' % (build, ver.get('entry')))
if a.expect_build and build != a.expect_build:
    print('VERDICT: FAIL - origin serves %s, expected %s' % (build, a.expect_build)); sys.exit(1)
meta = json.loads(get('meta.json'))
parts = [f for f in meta['files'] if f['k'] == kind]
if not parts:
    print('VERDICT: NO RESULT - the served meta.json names no %r part' % kind); sys.exit(2)
key = base64.b64decode(open(KEY_PATH).read().strip())
blob = b''
for p in parts:
    raw = get(p['n'])
    if hashlib.sha256(raw).hexdigest() != p['h']:
        print('VERDICT: FAIL - served part %s does not hash to the meta record' % p['n']); sys.exit(1)
    blob += AESGCM(key).decrypt(base64.b64decode(p['iv']), raw, None)
doc = json.loads(gzip.decompress(blob).decode())
print('part kind %r: %d part(s), %d top-level keys' % (kind, len(parts), len(doc)))

if spec.get('list'):
    if spec['list'] in doc:
        doc = doc[spec['list']]
    else:
        for k in spec['list'].split('/'):
            doc = doc[k]
    print('list %r holds %d entries' % (spec['list'], len(doc) if isinstance(doc, list) else -1))

index = {}
def walk(o, section=None):
    if isinstance(o, dict):
        ident = o.get('id', o.get('key'))
        if ident is not None:
            index.setdefault((section, str(ident)), []).append(o)
            index.setdefault((None, str(ident)), []).append(o)
        for v in o.values():
            walk(v, section)
    elif isinstance(o, list):
        for v in o:
            walk(v, section)
for sec, obj in (doc.items() if isinstance(doc, dict) else []):
    walk(obj, sec)
if isinstance(doc, list):
    for e in doc:
        if isinstance(e, dict) and (e.get('id') is not None or e.get('key') is not None):
            ident = str(e.get('id', e.get('key')))
            index.setdefault((None, ident), []).append(e)
            index.setdefault(('', ident), []).append(e)

tested = 0; bad = []
for c in spec.get('claims', []):
    hits = index.get((c.get('section'), str(c['id'])), [])
    if not hits:
        bad.append((c, 'no match')); continue
    if len(hits) > 1:
        bad.append((c, '%d matches' % len(hits))); continue
    tested += 1
    if 'value' in c and hits[0].get(c['field']) != c['value']:
        bad.append((c, 'served %r, expected %r' % (hits[0].get(c['field']), c['value'])))
    elif 'value' not in c and c['field'] not in hits[0]:
        bad.append((c, 'field absent'))
for c in spec.get('counts', []):
    if isinstance(doc, list):
        pop = [e for e in doc if isinstance(e, dict)]
    elif isinstance(doc, dict) and isinstance(doc.get('LECTURES'), list):
        pop = [e for e in doc['LECTURES'] if isinstance(e, dict)]
    else:
        pop = []
        for sec, obj in doc.items():
            for arr in (obj.values() if isinstance(obj, dict) else []):
                if isinstance(arr, list):
                    pop += [e for e in arr if isinstance(e, dict) and 'id' in e]
    where = c.get('where', {})
    n = len(pop)
    if 'has_int' in where:
        n = sum(1 for e in pop if isinstance(e.get(where['has_int']), int))
    elif 'missing' in where:
        n = sum(1 for e in pop if where['missing'] not in e)
    elif 'section_contains' in where:
        n = 0
        for sec, obj in doc.items():
            if where['section_contains'] in sec and isinstance(obj, dict):
                for arr in obj.values():
                    if isinstance(arr, list):
                        n += sum(1 for e in arr if isinstance(e, dict) and 'id' in e)
    print('COUNT %-40s %d' % (c['name'], n))

print('TESTED: %d of %d claim(s)' % (tested, len(spec.get('claims', []))))
if not tested and spec.get('claims'):
    print('VERDICT: NO RESULT - no claim was tested, so this run says nothing about the pack'); sys.exit(2)
for c, why in bad:
    print('  MISMATCH %s/%s %s: %s' % (c.get('section'), c['id'], c['field'], why))
if bad:
    print('VERDICT: FAIL - %d of %d claim(s) do not hold on the served pack' % (len(bad), len(spec['claims']))); sys.exit(1)
print('VERDICT: PASS - every claim holds on the served pack at build %s' % build)
