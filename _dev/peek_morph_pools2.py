import base64, collections, gzip, json

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())

meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)

families = {}
for k, ps in groups.items():
    try:
        buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None)
                       for p in ps)
        families[k] = json.loads(gzip.decompress(buf))
    except Exception as e:
        families[k] = None
print('families:', {k: (type(v).__name__ if v is not None else 'FAIL') for k, v in sorted(families.items())})

want = ['morph/questions', 'morph/deck', 'morph/deck2', 'morph/images', 'morph/ashindex',
        'data/imgsbaAsh21', 'data/atlassba', 'data/bcatlas', 'data/bainatlas']
for w in want:
    hit = None
    for fk, fv in families.items():
        if isinstance(fv, dict) and w in fv:
            hit = (fk, fv[w])
            break
    if not hit:
        print('%-22s NOT FOUND' % w)
        continue
    fk, v = hit
    if isinstance(v, dict):
        lists = {kk: len(vv) for kk, vv in v.items() if isinstance(vv, list)}
        print('%-22s in family %-3s dict %s' % (w, fk, lists))
        for kk, vv in v.items():
            if isinstance(vv, list) and vv:
                print('      %s sample: %s' % (kk, json.dumps(vv[0])[:280]))
    elif isinstance(v, list):
        print('%-22s in family %-3s list %d; sample %s' % (w, fk, len(v), json.dumps(v[0])[:280] if v else '-'))
