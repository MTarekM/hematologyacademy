#!/usr/bin/env python3
"""How many ASH Review Series weeks does the app define, and how many have data?"""
import base64, collections, gzip, json, re, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
APP = ROOT + '/assets/app-8caec67935ec9a32.js'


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
    s = bs.get('s', {})
    for k in ('data/wk1', 'data/wk2'):
        rows = rows_of(s.get(k))
        der = sum(1 for r in rows if isinstance(r, dict) and r.get('derived'))
        print('%-12s rows %3d | derived %3d | shown %3d' % (k, len(rows), der, len(rows) - der))
    app = open(APP, encoding='utf-8', errors='replace').read()
    # the week list the tabs are built from
    m = re.search(r'os=\[\{[^\]]{0,4000}\}\]', app)
    if m:
        txt = m.group(0)
        labels = re.findall(r'label:"([^"]{3,60})"', txt)
        ns = re.findall(r'n:(\d+)', txt)
        print('\napp defines %d week tabs (n=%s..%s)' % (len(labels), ns[0] if ns else '?', ns[-1] if ns else '?'))
        print('first labels:', labels[:4])
    else:
        print('\nweek list pattern not found; searching for wk- tab construction')
        i = app.find('Xe("wk-')
        print(app[max(0, i - 500):i + 200])


if __name__ == '__main__':
    sys.exit(main())
