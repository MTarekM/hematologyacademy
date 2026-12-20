import base64
import gzip
import json
import re
import urllib.request
from collections import Counter

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

S = 'https://mtarekm.github.io/hematologyacademy/'
key = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.loads(urllib.request.urlopen(S + 'meta.json').read())
ent = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
blob = urllib.request.urlopen(S + ent['n']).read()
pack = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(ent['iv']), blob, None)))
print('mrcp pack rows', len(pack))
aks = [str(r.get('ak') or '') for r in pack]
print('distinct ak', len(set(aks)))
print('samples:', aks[:6])
print('prefixes:', Counter(a[:12] for a in aks).most_common(6))
print('lengths:', Counter(len(a) for a in aks).most_common(5))
def shape_of(ak):
    s = re.sub(r'\d', '9', ak)
    s = re.sub(r'[a-z]', 'a', s)
    s = re.sub(r'[A-Z]', 'A', s)
    return s
print('shapes:', Counter(shape_of(a) for a in aks).most_common(6))
print('id samples:', [r.get('id') for r in pack][:4])
print('ak == id for:', sum(1 for r in pack if str(r.get('ak')) == str(r.get('id'))), 'rows')
