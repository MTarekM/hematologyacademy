#!/usr/bin/env python3
"""Inspect the seven course-tab banks in blob d and count their questions."""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def blob_d():
    meta = json.load(open(ROOT + '/meta.json'))
    ps = [x for x in meta['files'] if x['k'] == 'd']
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
    return json.loads(gzip.decompress(buf))


def count(v):
    """Count questions in one bank entry, whatever wrapper it uses."""
    if isinstance(v, list):
        return len(v)
    if isinstance(v, dict):
        for kk, vv in v.items():
            if isinstance(vv, list):
                return len(vv)
        return -1
    return -1


def main():
    d = blob_d()
    keys = sorted(k for k in d if k.startswith('data/ch-0'))
    print('course-tab keys in blob d:')
    for k in keys:
        v = d[k]
        shape = list(v)[:4] if isinstance(v, dict) else type(v).__name__
        print('  %-34s count=%-5s shape=%s' % (k, count(v), shape))
    print()
    for k in keys:
        v = d[k]
        inner = list(v.values())[0] if isinstance(v, dict) and v else v
        if isinstance(inner, list) and inner:
            print('  %s first item keys: %s' % (k, sorted(inner[0])[:14] if isinstance(inner[0], dict) else type(inner[0]).__name__))
    # what the app's Xe() resolves: does it match a prefix?
    print()
    for n in ('ch-01', 'ch-05', 'ch-06', 'ch-07'):
        matches = [k for k in d if k.startswith('data/' + n)]
        print('  prefix %s -> %s' % (n, matches))


if __name__ == '__main__':
    sys.exit(main())
