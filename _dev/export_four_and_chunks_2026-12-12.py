#!/usr/bin/env python3
"""Export four store records for the Step 2 CK lane, and print the served chunk table.

Records: s2ck-neuro-125, s2ck-neuro-144, s2ck-neuro-123, s2ck-neuro-236 - every field plus the watched-field
answer, which is the shape that saved a round trip last time.

The chunk table is for the toolchain lane: the ids, byte sizes and shas of the chunks index.html names,
read from the worktree that is about to be served.
"""
import base64, gzip, hashlib, json, os, re

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
WATCH = ('format', 'item_format', 'type', 'length_exemption')
IDS = ['s2ck-neuro-125', 's2ck-neuro-144', 's2ck-neuro-123', 's2ck-neuro-236']

meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
row = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
blob = open(os.path.join(ROOT, row['n']), 'rb').read()
assert hashlib.sha256(blob).hexdigest() == row['h']
items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
by = {x['id']: x for x in items}
build = re.search(r'ha-build" content="(z\d+)"', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1)

rows = []
for i in IDS:
    it = by.get(i)
    if it is None:
        rows.append({'id': i, 'NOT_IN_STORE': True})
        continue
    rows.append({'id': i, 'fields': it,
                 'watched_fields_present': {f: it[f] for f in WATCH if f in it},
                 'watched_fields_absent': [f for f in WATCH if f not in it]})
doc = {'read_at': 'build %s' % build, 'store': 'c:ug-items', 'blob': row['n'], 'blob_sha256': row['h'],
       'watched_fields': list(WATCH), 'rows': rows}
p = os.path.join(D, 's2ck-four-records-125-144-123-236-2026-12-12.json')
open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1))
print('export %s' % p)
for x in rows:
    if 'fields' in x:
        print('  %-16s stem %4d chars | watched present %s'
              % (x['id'], len(str(x['fields'].get('stem') or '')), x['watched_fields_present'] or 'none'))
    else:
        print('  %-16s NOT IN STORE' % x['id'])

print('\nSERVED CHUNK TABLE (from the worktree about to be served, build %s):' % build)
for name in sorted(set(re.findall(r'[a-z0-9]+-[0-9a-f]{8}\.js', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()))):
    path = os.path.join(ROOT, name)
    b = open(path, 'rb').read()
    n = None
    try:
        raw = b.decode('utf-8')
        arr = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
        n = len(arr)
    except Exception:
        pass
    print('  %-26s %10d B  sha256 %s  items %s' % (name, len(b), hashlib.sha256(b).hexdigest(), n if n is not None else '-'))
for k in ('c:ug-items', 'c:mrcp-items'):
    r = [x for x in meta['files'] if x['k'] == k][0]
    print('  %-26s %10d B  sha256 %s  (ciphertext)' % (r['n'], r['sz'], r['h']))
