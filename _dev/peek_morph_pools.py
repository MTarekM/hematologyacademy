import base64, collections, gzip, json

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())

meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)

want = ['morph/questions', 'morph/deck', 'morph/deck2', 'morph/images', 'morph/ashindex',
        'data/imgsbaAsh21', 'data/atlassba', 'data/bcatlas', 'data/bainatlas']
print('store keys:', len(groups))
for k in want:
    if k not in groups:
        print('%-22s MISSING' % k)
        continue
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None)
                   for p in groups[k])
    v = json.loads(gzip.decompress(buf))
    if isinstance(v, dict):
        print('%-22s dict keys %s' % (k, list(v)[:4]))
        for kk, vv in v.items():
            if isinstance(vv, list):
                print('    %s: %d rows; sample %s' % (kk, len(vv), json.dumps(vv[0])[:300] if vv else '-'))
                break
    else:
        print('%-22s list %d rows; sample %s' % (k, len(v), json.dumps(v[0])[:300] if v else '-'))
