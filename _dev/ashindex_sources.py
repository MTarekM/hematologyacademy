import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)
fam = {}
for k in ('s', 'd', 'x'):
    ps = groups.get(k) or []
    try:
        buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
        fam[k] = json.loads(gzip.decompress(buf))
    except Exception as e:
        print('family', k, 'failed', type(e).__name__)

for k in ('d', 'x'):
    v = fam.get(k) or {}
    print('== family', k, 'top keys', list(v)[:12])
    for kk, obj in v.items():
        if isinstance(obj, dict):
            for f, val in obj.items():
                if isinstance(val, list):
                    print('   %s.%s rows %d fields %s' % (kk, f, len(val), list(val[0].keys()) if val and isinstance(val[0], dict) else '?'))
        elif isinstance(obj, list):
            print('   %s rows %d fields %s' % (kk, len(obj), list(obj[0].keys()) if obj and isinstance(obj[0], dict) else '?'))

s = fam['s']
print('== s family keys containing index or catalog:',
      [k for k in s if re.search(r'index|catalog|ash', k, re.I)][:20])

# chunk
text = open(ROOT + '/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
refs = [m.start() for m in re.finditer(r'ashindex|ashIndex|ash_index', text)]
print('chunk references to ashindex:', len(refs))
for r in refs[:8]:
    print('   ', repr(text[max(0, r - 100):r + 100]))
