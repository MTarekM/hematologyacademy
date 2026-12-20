#!/usr/bin/env python3
"""Cut the atlas extract and describe the four atlas stores.

Clinical Hematology Atlas (data/atlassba.atlasSba), Blood Cells Atlas (data/bcatlas.bcAtlas),
Bain lymphoid and Bain myeloid (data/bainatlas.bainLym / bainMye). Per row: collection, the row's
stable key within that collection, and k, o, l where present. Nothing else.
"""
import argparse, base64, collections, csv, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
STORES = [('data/atlassba', 'atlasSba', 'Clinical Hematology Atlas'),
          ('data/bcatlas', 'bcAtlas', 'Blood Cells Atlas'),
          ('data/bainatlas', 'bainLym', 'Bain lymphoid'),
          ('data/bainatlas', 'bainMye', 'Bain myeloid')]


def blobs():
    meta = json.load(open(ROOT + '/meta.json'))
    groups = collections.defaultdict(list)
    for x in meta['files']:
        groups[x['k']].append(x)
    out = {}
    for k, ps in groups.items():
        try:
            buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
            out[k] = json.loads(gzip.decompress(buf))
        except Exception:
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/downloads')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    bs = blobs()
    d = bs.get('d', {})
    s_ = bs.get('s', {})
    merged = dict(d)
    merged.update(s_)   # the atlas stores live in the 's' family, not 'd'
    rows_out = []
    for store, field, label in STORES:
        v = merged.get(store, {}).get(field)
        if v is None:
            print('%-30s MISSING %s.%s' % (label, store, field))
            continue
        print('%-30s %4d rows | keys %s' % (label, len(v), sorted(v[0])[:14] if v else None))
        for r in v:
            key = r.get('id', r.get('qn', r.get('n')))
            rows_out.append({'collection': label, 'row_key': key,
                             'k': r.get('k', ''), 'o': r.get('o', ''),
                             'l': r.get('l', ''), 'plate': r.get('plate', ''),
                             'page': r.get('page', '')})
    print('\ntotal atlas rows %d' % len(rows_out))
    withk = sum(1 for r in rows_out if str(r['k']) != '')
    print('rows carrying k: %d | o: %d | l: %d | plate: %d' % (withk,
          sum(1 for r in rows_out if str(r['o']) != ''), sum(1 for r in rows_out if str(r['l']) != ''),
          sum(1 for r in rows_out if str(r['plate']) != '')))
    if a.write:
        p = '%s/atlas-rows-z475.csv' % a.out
        with open(p, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=['collection', 'row_key', 'k', 'o', 'l', 'plate', 'page'])
            w.writeheader()
            w.writerows(rows_out)
        print('written %s (%d rows)' % (p, len(rows_out)))
    else:
        print('dry run: nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
