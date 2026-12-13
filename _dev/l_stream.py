#!/usr/bin/env python3
"""Decrypt the L0..L15 part stream and look for the week banks there.

The sixteen L parts failed as individual gzip blobs, so they are fragments of one stream. This
concatenates their plaintexts in order and reports what the stream holds.
"""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def main():
    meta = json.load(open(ROOT + '/meta.json'))
    parts = [x for x in meta['files'] if x['k'].startswith('L')]
    parts.sort(key=lambda x: int(x['k'][1:]))
    print('parts:', [x['k'] for x in parts])
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(x['iv']), open(ROOT + '/' + x['n'], 'rb').read(), None) for x in parts)
    print('concatenated plaintext bytes:', len(buf), 'starts', buf[:2])
    d = json.loads(gzip.decompress(buf))
    print('stream type', type(d).__name__, 'keys', len(d))
    ks = list(d)
    print('first keys:', ks[:8])
    wk = [k for k in ks if 'wk' in k.lower()]
    print('week-ish keys:', wk[:20])
    for k in wk[:20]:
        v = d[k]
        rows = v if isinstance(v, list) else (list(v.values())[0] if isinstance(v, dict) and v else [])
        der = sum(1 for r in rows if isinstance(r, dict) and r.get('derived'))
        print('   %-24s rows %4d | derived %3d' % (k, len(rows) if hasattr(rows, '__len__') else -1, der))


if __name__ == '__main__':
    sys.exit(main())
