import json, base64, gzip, urllib.request, hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
m = json.load(open('/downloads/z299/meta.json'))
parts = [f for f in m['files'] if f['k'] == 's']
plains = []
for f in parts:
    b = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/' + f['n']).read()
    assert hashlib.sha256(b).hexdigest() == f['h'], f['n']
    p = AESGCM(KEY).decrypt(base64.b64decode(f['iv']), b, None)
    print(f['n'], 'plain', len(p), 'head', p[:6])
    plains.append(p)
cat = b''.join(plains)
print('concat plain', len(cat))
js = None
try:
    js = gzip.decompress(cat)
    print('multi-member gunzip ok', len(js))
except Exception as e:
    print('multi-member gunzip failed:', e)
    try:
        js = gzip.decompress(plains[0])
        print('part0 alone gunzips to', len(js))
    except Exception as e2:
        print('part0 alone failed:', e2)
if js:
    d = json.loads(js)
    print('type', type(d).__name__, 'entries', len(d))
    print('wk2 keys', [k for k in d if 'wk2' in k])
    print('sample keys', list(d)[:8])
