import json, base64, gzip, urllib.request, hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
m = json.load(open('/downloads/z299/meta.json'))
parts = [f for f in m['files'] if f['k'] == 's']
plains = []
for f in parts:
    b = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/' + f['n']).read()
    plains.append(AESGCM(KEY).decrypt(base64.b64decode(f['iv']), b, None))
d = json.loads(gzip.decompress(b''.join(plains)))
wk = d['data/wk2']
print('wk2 type', type(wk).__name__)
if isinstance(wk, dict):
    for k, v in wk.items():
        print('  key', k, type(v).__name__, len(v) if hasattr(v, '__len__') else v)
        if isinstance(v, list) and v:
            print('    first item type', type(v[0]).__name__)
            print('    first item', json.dumps(v[0])[:400] if not isinstance(v[0], str) else v[0][:200])
else:
    print('len', len(wk))
    print('first', json.dumps(wk[0])[:400])
