#!/usr/bin/env python3
"""What do the ASH, atlas and deck rows look like, and where are the image locator fields?

The image bank lane wants, per row: collection, stable question key, and the image locator fields
k, o, l plus the external link u. This prints the shape of every candidate store so the extract can
be cut from real fields rather than guessed ones.
"""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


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


def rows_of(v):
    if isinstance(v, list):
        return v
    if isinstance(v, dict):
        for vv in v.values():
            if isinstance(vv, list):
                return vv
    return []


def show(name, rows, n=2):
    print('== %s: %d rows' % (name, len(rows)))
    if rows and isinstance(rows[0], dict):
        print('   keys:', sorted(rows[0])[:24])
        for r in rows[:n]:
            print('   sample:', json.dumps({k: (str(r[k])[:60]) for k in list(r)[:14]}, ensure_ascii=False))


def main():
    bs = blobs()
    for fam in ('c:ash-2026', 'c:ash-2026-ab', 'c:index', 'x'):
        d = bs.get(fam)
        if not isinstance(d, dict):
            continue
        print('--- blob %s: %d keys' % (fam, len(d)))
        for k in list(d)[:6]:
            show('%s / %s' % (fam, k), rows_of(d[k]), 1)
    s = bs.get('s', {})
    for k in ('morph/deck', 'morph/deck2', 'morph/questions'):
        show('s / %s' % k, rows_of(s.get(k)), 2)
    d = bs.get('d', {})
    for k in ('morph/ashindex', 'data/ch-30-hematomorph', 'data/ch-25-learnhaem-frcpath-morph'):
        show('d / %s' % k, rows_of(d.get(k)), 1)


if __name__ == '__main__':
    sys.exit(main())
