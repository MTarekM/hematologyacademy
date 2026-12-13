#!/usr/bin/env python3
"""The consolidated fold into c:ug-items, the store that carries s2ck-*, S3-* and the legacy/block ids.

THE TWO STORES, because getting this wrong reports finished items as missing:
  s1-*  ids live in the step1 chunk (step1-<hash>.js, named in index.html).
  s2ck-*, S3-*, s1-legacy-*, s1-pat-43xx live in c:ug-items, the encrypted blob (meta.json row, one .bin).
An id in a payload is not free because it looks sequential: s2ck-mic runs 1001..9717 with 339 items, so
"the next number" is a guess and a collision is a silent overwrite. Every addition is checked by id
against the store before it is written.

usage: fold_ugitems_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from ug_strip_list import assert_clean

ADDITIONS = [
    ('s2ck-ep-tranche2-2items-2026-12-12-2202576e.json', None),
    ('s2ck-ep-tranche3-2items-2026-12-12-1a86459f.json', None),
    ('step3-vignette-batch-S3-17-b3-2026-12-12-916f0daa.json', None),
    ('legacy-inwin-batch03-2026-12-12-32a29473.json', 'w11/v38/78bbdb04'),
    ('legacy-inwin-batch04-2026-12-12-0d8c183a.json', 'w11/v38/78bbdb04'),
    ('legacy-inwin-batch05-2026-12-12-8462280d.json', 'w11/v38/78bbdb04'),
    ('block59-1dc63779.json', 'w14/v55/47bfb881'),
    ('block60-ec1f62c1.json', 'w14/v55/47bfb881'),
]
REWRITES = [
    's2ck-neuro-tranche2-2rewrites-2026-12-12-a1d2efc0.json',
    's2ck-neuro-tranche3-6rewrites-2026-12-12-67389aca.json',
]


def rows_of(path):
    d = json.load(open(path, encoding='utf-8'))
    if isinstance(d, list):
        return d
    return d.get('items') or d.get('rows') or []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    plain = gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None))
    items = json.loads(plain)
    if not isinstance(items, list):
        raise SystemExit('STOP: c:ug-items is not a list')
    print('store      c:ug-items  %s  %d items  (served h %s)' % (row['n'], len(items), row['h'][:16]))
    if enc(items).encode() != plain:
        raise SystemExit('STOP: the store does not re-serialise byte for byte')
    before = json.loads(plain)
    by = {x['id']: x for x in items}
    if len(by) != len(items):
        raise SystemExit('STOP: duplicate ids in the store')

    added, touched = [], {}

    for fn, pin in ADDITIONS:
        p = os.path.join(D, fn)
        rr = rows_of(p)
        print('  add        %-52s %d rows%s' % (fn[:52], len(rr), ('  gated ' + pin) if pin else ''))
        for r in rr:
            if r['id'] in by:
                raise SystemExit('STOP: addition %s is ALREADY SERVED - a collision, not a duplicate' % r['id'])
            items.append(dict(r))
            by[r['id']] = items[-1]
            added.append(r['id'])
            touched.setdefault(r['id'], set()).update(r.keys())

    for fn in REWRITES:
        rr = rows_of(os.path.join(D, fn))
        print('  rewrite    %-52s %d rows' % (fn[:52], len(rr)))
        for r in rr:
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: %s is not served' % r['id'])
            f = r['field']
            if str(it.get(f) or '') != str(r['before']):
                raise SystemExit('STOP: %s %s does not hold the payload before-text' % (r['id'], f))
            it[f] = r['after']
            touched.setdefault(r['id'], set()).add(f)
            print('     %-16s %-12s %d -> %d chars' % (r['id'], f, len(str(r['before'])), len(str(r['after']))))

    bad = []
    for old, new in zip(before, items):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
            if old['id'] in added:
                continue
            if diff - touched[old['id']]:
                bad.append((old['id'], sorted(diff - touched[old['id']])))
        elif enc(old) != enc(new):
            bad.append((old['id'], ['changed but never named']))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d added, %d replaced, %d of %d records touched; every other record byte-identical'
          % (len(added), len(touched) - len(added), len(touched), len(items)))
    print('  ids added (%d): %s' % (len(added), ', '.join(added)))
    print('  ids replaced (%d): %s' % (len(touched) - len(added), ', '.join(sorted(set(touched) - set(added)))))

    assert_clean(items, 'c:ug-items')  # refuses to write a part carrying a strip-list field
    new_plain = enc(items).encode()
    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(new_plain, mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('  blob       %s -> %s (%d -> %d B) | iv %s'
          % (row['n'], name, len(blob), len(ct), base64.b64encode(iv).decode()))
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    print('  items      %d -> %d' % (len(before), len(items)))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'wb').write(ct)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(
        json.dumps(meta, ensure_ascii=False, separators=(',', ':')))
    print('written    %s, meta.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
