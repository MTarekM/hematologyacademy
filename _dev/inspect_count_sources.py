import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)
print('families:', {k: len(v) for k, v in groups.items() if k.startswith('c:')})

for fam in ('c:ug-items', 'c:mrcp-items'):
    ps = groups[fam]
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
    d = json.loads(gzip.decompress(buf))
    print('==', fam, 'parts', [(p['n'], p['k']) for p in ps])
    if isinstance(d, dict):
        for k, v in d.items():
            if isinstance(v, list):
                print('   %s rows %d fields %s' % (k, len(v), list(v[0].keys())[:18] if v and isinstance(v[0], dict) else '?'))
                for f in ('step', 'part', 'paper', 'exam', 'track'):
                    if v and isinstance(v[0], dict) and f in v[0]:
                        print('      %s distribution: %s' % (f, dict(collections.Counter(str(r.get(f)) for r in v).most_common(8))))
            elif isinstance(v, dict):
                print('   %s dict keys %s' % (k, list(v.keys())[:8]))
    elif isinstance(d, list):
        print('   rows %d fields %s' % (len(d), list(d[0].keys())[:18]))
        for f in ('step', 'part', 'paper', 'exam', 'track'):
            if f in d[0]:
                print('      %s distribution: %s' % (f, dict(collections.Counter(str(r.get(f)) for r in d).most_common(8))))
