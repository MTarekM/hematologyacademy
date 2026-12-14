import json, base64, gzip, urllib.request, hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
m = json.load(open('/downloads/z299/meta.json'))
parts = [f for f in m['files'] if f['k'] == 's']
plains = []
for f in parts:
    b = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/' + f['n']).read()
    plains.append(AESGCM(KEY).decrypt(base64.b64decode(f['iv']), b, None))
served = b''.join(plains)
d = json.loads(gzip.decompress(served))
print('served compressed bytes', len(served), '3-part cap', 3 * 4194304)

for level in (9, 6):
    for ensure in (False, True):
        enc = json.dumps(d, ensure_ascii=ensure, separators=(',', ':')).encode()
        gz = gzip.compress(enc, level)
        print('level', level, 'ensure_ascii', ensure, '-> plain', len(enc), 'gz', len(gz), 'identical to served:', gz == served)
