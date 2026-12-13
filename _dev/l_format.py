#!/usr/bin/env python3
"""What format is the L stream? Inspect the head and try JSON."""
import base64, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def main():
    meta = json.load(open(ROOT + '/meta.json'))
    parts = sorted([x for x in meta['files'] if x['k'].startswith('L')], key=lambda x: int(x['k'][1:]))
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(x['iv']), open(ROOT + '/' + x['n'], 'rb').read(), None) for x in parts)
    print('bytes', len(buf))
    print('head hex:', buf[:32].hex())
    print('head text:', buf[:120])
    for label, fn in (('gzip@0', lambda b: gzip.decompress(b)),
                      ('gzip@4', lambda b: gzip.decompress(b[4:])),
                      ('json', lambda b: json.loads(b)),
                      ('json@4', lambda b: json.loads(b[4:]))):
        try:
            d = fn(buf)
            print(label, '-> OK', type(d).__name__, (len(d) if hasattr(d, '__len__') else ''))
            if isinstance(d, dict):
                print('   keys:', list(d)[:6])
            return
        except Exception as e:
            print(label, '->', type(e).__name__, str(e)[:60])


if __name__ == '__main__':
    sys.exit(main())
