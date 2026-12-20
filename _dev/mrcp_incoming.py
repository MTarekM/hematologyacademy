#!/usr/bin/env python3
"""Collect the MRCP incoming rows from the fourteen deliveries, verify them against the served bank,
and write part-1 and part-2 banks for a gate run.

usage: mrcp_incoming.py [--write]
"""
import base64, glob, gzip, hashlib, json, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
FILES = [
 'mrcp1-stat-fold-502-585-2026-12-13.json',
 'mrcp1-card-331-342-final-2026-12-13.json',
 'mrcp1-card-343-344-2026-12-13.json',
 'mrcp1-gastro-411-416-recut-z454-delivery-2026-12-13.json',
 'mrcp1-gastro-417-432-delivery-2026-12-13.json',
 'mrcp1-gastro-433-442-delivery-2026-12-13.json',
 'mrcp1-gastro-443-448-delivery-2026-12-13.json',
 'mrcp2-gastro-001-016-delivery-2026-12-13.json',
 'mrcp2-gastro-017-031-delivery-v2-2026-12-13.json',
 'mrcp2-gastro-032-037-delivery-2026-12-13.json',
 'mrcp2-gastro-038-043-delivery-v2-2026-12-13.json',
 'pharm-A-fold-delivery-recut-z454-2026-12-13.json',
 'pharm-B-fold-delivery-2026-12-13.json',
]


def walk(o, out):
    if isinstance(o, dict):
        if 'id' in o and 'options' in o and 'stem' in o:
            out.append(o)
            return
        for v in o.values():
            walk(v, out)
    elif isinstance(o, list):
        for v in o:
            walk(v, out)


rows = {}
per_file = {}
for f in FILES:
    d = json.load(open('/downloads/' + f, encoding='utf-8'))
    got = []
    walk(d, got)
    for r in got:
        if r['id'] in rows:
            raise SystemExit('STOP: %s duplicated across deliveries' % r['id'])
        rows[r['id']] = r
    per_file[f] = len(got)

key = base64.b64decode(open(KEY).read().strip())
meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
mr = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
blob = urllib.request.urlopen(SITE + mr['n']).read()
served = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(mr['iv']), blob, None)))
sids = {r['id'] for r in served}

print('served bank', mr['n'], len(served), 'rows')
for f, n in per_file.items():
    print('  %-56s %3d' % (f, n))
print('collected', len(rows), 'unique ids')
clash = [i for i in rows if i in sids]
print('collisions with the served bank:', len(clash), clash[:5])
noak = [i for i, r in rows.items() if not str(r.get('ak') or '').strip()]
badak = [i for i, r in rows.items() if r.get('ak') and r['ak'] != i]
print('rows with no ak:', len(noak), '| rows whose ak is not their id:', len(badak))
from collections import Counter
print('by part:', Counter(str(r.get('part')) for r in rows.values()))
print('by chapter:', Counter(str(r.get('chapter')) for r in rows.values()))
p1 = [r for r in rows.values() if str(r.get('part')) == '1']
p2 = [r for r in rows.values() if str(r.get('part')) == '2']
print('part1', len(p1), 'part2', len(p2))
if '--write' in sys.argv:
    json.dump(p1, open('/tmp/bank_mrcp1_incoming.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(p2, open('/tmp/bank_mrcp2_incoming.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('written /tmp/bank_mrcp1_incoming.json and /tmp/bank_mrcp2_incoming.json')
