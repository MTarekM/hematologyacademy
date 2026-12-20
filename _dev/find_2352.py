import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)
fam = {}
for k in ('s', 'd', 'x', 'l'):
    ps = groups.get(k) or []
    try:
        buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
        fam[k] = json.loads(gzip.decompress(buf))
    except Exception as e:
        print('family', k, 'failed', type(e).__name__)

print('s family keys (%d):' % len(fam['s']))
for k in sorted(fam['s']):
    obj = fam['s'][k]
    n = ''
    if isinstance(obj, dict):
        n = ','.join('%s:%d' % (f, len(v)) for f, v in obj.items() if isinstance(v, list))
    print('   %-28s %s' % (k, n))

print()
print('any list of exactly 2352 rows anywhere:')
for fk, fv in fam.items():
    for k, obj in (fv.items() if isinstance(fv, dict) else []):
        if isinstance(obj, dict):
            for f, v in obj.items():
                if isinstance(v, list) and len(v) == 2352:
                    print('   %s %s.%s fields %s' % (fk, k, f, list(v[0].keys())[:8]))
        elif isinstance(obj, list) and len(obj) == 2352:
            print('   %s %s fields %s' % (fk, k, list(obj[0].keys())[:8]))
