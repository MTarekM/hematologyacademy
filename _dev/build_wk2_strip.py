import json, base64, gzip, urllib.request, hashlib, re, os, subprocess, collections
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
CHUNK = 4194304

m = json.load(open(ROOT + '/meta.json'))
sidx = [i for i, f in enumerate(m['files']) if f['k'] == 's']
plains = []
for i in sidx:
    f = m['files'][i]
    b = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/' + f['n']).read()
    assert hashlib.sha256(b).hexdigest() == f['h'], f['n']
    plains.append(AESGCM(KEY).decrypt(base64.b64decode(f['iv']), b, None))
served = b''.join(plains)
d = json.loads(gzip.decompress(served))
before = json.loads(json.dumps(d))

PAT = re.compile(r'^Answer key Q(\d+)(\s*\([ivx]+\))?\s*[:.\-\u2013]?\s*')
rows = d['data/wk2']['wk2hb']
stripped = []
for r in rows:
    rat = r.get('rationale')
    if isinstance(rat, str) and PAT.match(rat):
        new = PAT.sub('', rat, count=1)
        if new != rat:
            r['rationale'] = new
            stripped.append(r['n'])
print('rows stripped', len(stripped))

# proof: nothing but those rationales changed
diffs = []
for a, b in zip(before['data/wk2']['wk2hb'], rows):
    assert a['n'] == b['n']
    for k in set(a) | set(b):
        if a.get(k) != b.get(k):
            diffs.append((b['n'], k))
print('field diffs', len(diffs), 'all rationale:', all(k == 'rationale' for _, k in diffs))
print('diff ids == stripped ids:', set(i for i, _ in diffs) == set(stripped))
# whole-document proof: every other top-level key identical
other = [k for k in before if k != 'data/wk2']
print('other top keys identical:', all(before[k] == d[k] for k in other), 'count', len(other))
print('wk2 other buckets identical:', all(before['data/wk2'][k] == d['data/wk2'][k] for k in before['data/wk2'] if k != 'wk2hb'))

enc = json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode()
open('/tmp/wk2_stripped.json', 'wb').write(enc)
print('plain bytes', len(enc), '(served', len(gzip.decompress(served)), ')')
