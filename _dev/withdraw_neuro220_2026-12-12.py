#!/usr/bin/env python3
"""Export four store rows, then apply the s2ck-neuro-220 withdrawal.

The withdrawal drops one id from c:ug-items: the record says it is the same item as s2ck-neuro-98, and a
removal needs no before value - but the record quotes both rows so a later reader can judge the call
without re-reading the bank.

usage: withdraw_neuro220_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
WITHDRAW = 's2ck-neuro-220'
SURVIVOR = 's2ck-neuro-98'
REC = 's2ck-neuro-220-withdrawal-2026-12-12-e4566142.json'
REC_SHA = 'da871ab84f1e3cccad900c314e3d95a0bedc30fce2dde5497e9f590f4acba1ff'
WATCH = ('format', 'item_format', 'type', 'length_exemption')
EXPORT_IDS = ['s2ck-psy-167', 's2ck-gi-263', 's2ck-neuro-192', 's2ck-neuro-98']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
    by = {x['id']: x for x in items}
    print('store      c:ug-items %s, %d items' % (row['n'], len(items)))

    # the four-row export, written before anything changes
    rows = []
    for i in EXPORT_IDS:
        it = by.get(i)
        if it is None:
            rows.append({'id': i, 'NOT_IN_STORE': True})
            continue
        rows.append({'id': i, 'fields': it,
                     'watched_fields_present': {f: it[f] for f in WATCH if f in it},
                     'watched_fields_absent': [f for f in WATCH if f not in it]})
    doc = {'read_at': 'build z374', 'store': 'c:ug-items', 'blob': row['n'], 'blob_sha256': row['h'],
           'watched_fields': list(WATCH), 'rows': rows}
    out = os.path.join(D, 's2ck-four-store-records-2026-12-12.json')
    open(out, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1))
    print('  export     %s (%d rows)' % (out, len(rows)))
    for x in rows:
        if 'fields' in x:
            print('     %-16s watched present %s' % (x['id'], x['watched_fields_present'] or 'none'))

    rec_path = os.path.join(D, REC)
    if hashlib.sha256(open(rec_path, 'rb').read()).hexdigest() != REC_SHA:
        raise SystemExit('STOP: the withdrawal record sha does not match')
    rec = json.load(open(rec_path, encoding='utf-8'))
    if not rec['action'].startswith('drop ' + WITHDRAW):
        raise SystemExit('STOP: the record does not ask for this drop')
    if WITHDRAW not in by:
        raise SystemExit('STOP: %s is not served, so there is nothing to drop' % WITHDRAW)
    if SURVIVOR not in by:
        raise SystemExit('STOP: the survivor %s is not served' % SURVIVOR)

    before = json.loads(json.dumps(items))
    items = [x for x in items if x['id'] != WITHDRAW]
    print('  withdraw   %s dropped; survivor %s present; %d -> %d items'
          % (WITHDRAW, SURVIVOR, len(before), len(items)))
    bad = [o['id'] for o in before if o['id'] != WITHDRAW
           and enc(o) != enc(next(x for x in items if x['id'] == o['id']))]
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: 1 record removed, every other record byte-identical')

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('  blob       %s -> %s (%d -> %d B)' % (row['n'], name, len(blob), len(ct)))
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    print('  build      %s -> %s' % (build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'wb').write(ct)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        html.replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, meta.json, index.html, sw.js, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
