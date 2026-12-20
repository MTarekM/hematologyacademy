#!/usr/bin/env python3
"""Two store exports (neuro-195, neuro-198) and the ten-id served diff for the endocrine/GI lane."""
import base64, gzip, hashlib, json, os, re

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
row = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']),
                                                       open(os.path.join(ROOT, row['n']), 'rb').read(), None)))
by = {x['id']: x for x in items}
build = re.search(r'ha-build" content="(z\d+)"', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1)
WATCH = ('format', 'item_format', 'type', 'length_exemption')

rows = []
for i in ('s2ck-neuro-195', 's2ck-neuro-198'):
    it = by.get(i)
    rows.append({'id': i, 'fields': it,
                 'watched_fields_present': {f: it[f] for f in WATCH if f in it},
                 'watched_fields_absent': [f for f in WATCH if f not in it]})
doc = {'read_at': 'build %s' % build, 'store': 'c:ug-items', 'blob': row['n'], 'blob_sha256': row['h'],
       'watched_fields': list(WATCH), 'rows': rows}
p = os.path.join(D, 's2ck-neuro195-198-records-2026-12-12.json')
open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1))
for x in rows:
    print('%-16s stem %4d chars | page %s | watched %s'
          % (x['id'], len(str(x['fields'].get('stem') or '')), x['fields'].get('page'),
             x['watched_fields_present'] or 'none'))
print('export %s' % p)

raw = open(os.path.join(ROOT, 'step1-92df4a0f.js'), encoding='utf-8').read()
served = {x['id']: x for x in json.loads(raw[raw.index('['):raw.rindex(']') + 1])}
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
P = [('step1-psyendo-git_2026-12-12_2items_s1-git-3137-3138 (1).json', '3268655214ccc4ed'),
     ('step1-psyendo-git_2026-12-12_2items_s1-git-3139-3140 (1).json', 'a98293657b944221'),
     ('step1-psyendo-git_2026-12-12_2items_s1-git-3141-3142 (1).json', '3321f8c0890d6e48'),
     ('step1-psyendo-git_2026-12-12_2items_s1-git-3143-3144 (1).json', 'fdba31f3f45b6003'),
     ('step1-psyendo-git_2026-12-12_2items_s1-git-3145-3146 (1).json', '4aa4e71d63cadbb3')]
print('\nTEN-ID DIFF vs the five payloads (served chunk step1-92df4a0f.js, %d items):' % len(served))
for fn, sh in P:
    d = json.load(open(os.path.join(D, fn), encoding='utf-8'))
    rr = d if isinstance(d, list) else (d.get('items') or d.get('rows'))
    for r in rr:
        s = served.get(r['id'])
        if s is None:
            print('  %-16s %-16s NOT SERVED' % (r['id'], sh))
            continue
        diff = sorted(k for k in set(r) | set(s) if enc(r.get(k)) != enc(s.get(k)))
        print('  %-16s %-16s %s' % (r['id'], sh, 'IDENTICAL' if not diff else 'differs in ' + ','.join(diff)))
