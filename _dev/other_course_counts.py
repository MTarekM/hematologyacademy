#!/usr/bin/env python3
"""The same question for the other course chips: ASH Hematology Review Series and Morphology."""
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
    d = bs.get('d', {})
    print('=== ASH Hematology Review Series: wk-* banks in blob d ===')
    wk = sorted(k for k in d if '/wk-' in k)
    tot = shown = 0
    for k in wk:
        rows = rows_of(d[k])
        der = sum(1 for r in rows if isinstance(r, dict) and r.get('derived'))
        tot += len(rows)
        shown += len(rows) - der
        print('  %-34s rows %3d | derived %3d | shown %3d' % (k, len(rows), der, len(rows) - der))
    print('  TOTAL rows %d, shown after the derived filter %d' % (tot, shown))
    print()
    print('=== keys mentioning morph / image across blobs ===')
    for fam, dd in sorted(bs.items()):
        if not isinstance(dd, dict):
            continue
        ks = [k for k in dd if 'morph' in k.lower() or 'ashimg' in k.lower() or 'image' in k.lower()]
        if ks:
            print('  %-8s %d keys, e.g. %s' % (fam, len(ks), ks[:5]))
            for k in ks[:5]:
                print('        %-32s rows %d' % (k, len(rows_of(dd[k]))))


if __name__ == '__main__':
    sys.exit(main())
