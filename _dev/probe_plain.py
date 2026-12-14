import json, base64, gzip, urllib.request, hashlib, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
m = json.load(open('/downloads/z299/meta.json'))
parts = [f for f in m['files'] if f['k'] == 's']
plains = []
for f in parts:
    b = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/' + f['n']).read()
    plains.append(AESGCM(KEY).decrypt(base64.b64decode(f['iv']), b, None))
served = b''.join(plains)
plain = gzip.decompress(served)
open('/tmp/served_s.gz', 'wb').write(served)
open('/tmp/served_s.json', 'wb').write(plain)
d = json.loads(plain)
enc = json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode()
print('served plain bytes', len(plain), 're-serialised', len(enc), 'byte-identical:', enc == plain)
open('/tmp/reser.json', 'wb').write(enc)
