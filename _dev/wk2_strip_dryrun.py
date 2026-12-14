import json, base64, gzip, urllib.request, hashlib, re, collections
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
m = json.load(open('/downloads/z299/meta.json'))
parts = [f for f in m['files'] if f['k'] == 's']
plains = []
for f in parts:
    b = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/' + f['n']).read()
    assert hashlib.sha256(b).hexdigest() == f['h'], f['n']
    plains.append(AESGCM(KEY).decrypt(base64.b64decode(f['iv']), b, None))
d = json.loads(gzip.decompress(b''.join(plains)))
rows = d['data/wk2']['wk2hb']
print('rows', len(rows), 'keys', sorted(rows[0]))

PAT = re.compile(r'^Answer key Q(\d+)(\s*\([ivx]+\))?\s*[:.\-\u2013]?\s*')
hits = [r for r in rows if isinstance(r.get('rationale'), str) and PAT.match(r['rationale'])]
print('rows carrying the prefix in rationale:', len(hits), 'of', len(rows))
style = collections.Counter()
buckets = collections.defaultdict(list)
for r in hits:
    new = PAT.sub('', r['rationale'], count=1)
    f = new[:1]
    if f.islower():
        k = 'lowercase start'
    elif f.isdigit():
        k = 'digit start'
    else:
        k = 'capital start'
    style[k] += 1
    buckets[k].append(r['n'])
print('remainder start:', dict(style))
for k in buckets:
    print(k, '->', buckets[k])
empt = [r['n'] for r in hits if not PAT.sub('', r['rationale'], count=1).strip()]
print('rows that would become empty:', empt)
other = collections.Counter()
for r in rows:
    for k, v in r.items():
        if k != 'rationale' and isinstance(v, str) and PAT.match(v):
            other[k] += 1
print('prefix present in other fields:', dict(other))
print('id range', min(r['n'] for r in rows), max(r['n'] for r in rows))
print('rows without the prefix:', len(rows) - len(hits))
for r in hits[:4]:
    print('\n', r['n'])
    print('  before:', r['rationale'][:120].replace('\n', ' '))
    print('  after :', PAT.sub('', r['rationale'], count=1)[:120].replace('\n', ' '))
