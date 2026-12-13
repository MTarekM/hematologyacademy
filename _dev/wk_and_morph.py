#!/usr/bin/env python3
"""Locate the ASH Review Series week banks and check the Morphology bank's derived flags."""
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


def main():
    bs = blobs()
    print('=== every key containing "wk" ===')
    for fam, d in sorted(bs.items()):
        if isinstance(d, dict):
            ks = [k for k in d if 'wk' in k.lower()]
            if ks:
                print('  %-8s %d: %s' % (fam, len(ks), ks[:10]))
    print()
    s = bs.get('s', {})
    for k in ('morph/questions', 'morph/deck', 'morph/deck2'):
        rows = rows_of(s.get(k))
        der = sum(1 for r in rows if isinstance(r, dict) and r.get('derived'))
        print('  %-20s rows %3d | derived %3d' % (k, len(rows), der))
    d = bs.get('d', {})
    for k in ('data/ch-25-learnhaem-frcpath-morph', 'data/ch-30-hematomorph'):
        rows = rows_of(d.get(k))
        der = sum(1 for r in rows if isinstance(r, dict) and r.get('derived'))
        print('  %-34s rows %3d | derived %3d' % (k, len(rows), der))


if __name__ == '__main__':
    sys.exit(main())
