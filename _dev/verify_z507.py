import json, base64, gzip, urllib.request, hashlib, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/meta.json'))
parts = [f for f in meta['files'] if f['k'] == 's']
print('served s parts', [(f['n'], f['sz']) for f in parts])
plains = []
for f in parts:
    b = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/' + f['n']).read()
    assert hashlib.sha256(b).hexdigest() == f['h'], f['n']
    plains.append(AESGCM(KEY).decrypt(base64.b64decode(f['iv']), b, None))
d = json.loads(gzip.decompress(b''.join(plains)))
rows = d['data/wk2']['wk2hb']
print('entries', len(d), 'wk2 rows', len(rows))
PAT = re.compile(r'^Answer key Q(\d+)')
still = [r['n'] for r in rows if isinstance(r.get('rationale'), str) and PAT.match(r['rationale'])]
print('rows still carrying the prefix:', len(still))
lower = [r['n'] for r in rows if isinstance(r.get('rationale'), str) and r['rationale'][:1].islower()]
digit = [r['n'] for r in rows if isinstance(r.get('rationale'), str) and r['rationale'][:1].isdigit()]
print('rationales starting lowercase:', len(lower), '| starting with a digit:', len(digit), digit)
# a spot check that untouched content survived: the first row's stem and the count of keys
print('row0 stem:', rows[0]['stem'][:80])
print('top-level keys unchanged:', len(d) == 262)
print('sample stripped row:', [r['n'] for r in rows if isinstance(r.get('rationale'), str)][:3])
