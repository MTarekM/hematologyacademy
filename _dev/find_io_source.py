import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)


def load(k):
    ps = groups.get(k) or []
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
    return json.loads(gzip.decompress(buf))


def io_ids(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r',io=\[', text)
    if not m:
        return None
    start = text.index('[', m.start())
    depth = 0
    for j in range(start, len(text)):
        if text[j] == '[':
            depth += 1
        elif text[j] == ']':
            depth -= 1
            if depth == 0:
                break
    return re.findall(r'id:"([^"]+)"', text[start:j + 1])


served = set(io_ids(ROOT + '/assets/app-8aa95b89ffcb5f1b.js'))
prev = io_ids(ROOT + '/preview/assets/app-C3REAaR_.js')
print('served io %d ids; preview io %d ids; identical sets: %s' % (len(served), len(prev), set(prev) == served))

# every array in every family whose length is 3544, and every array of dicts with an id field
found = []
for k in ('s', 'd', 'x', 'l'):
    try:
        fv = load(k)
    except Exception:
        continue
    for key, obj in fv.items():
        items = []
        if isinstance(obj, dict):
            items = [(key + '.' + f, v) for f, v in obj.items() if isinstance(v, list)]
        elif isinstance(obj, list):
            items = [(key, obj)]
        for name, v in items:
            if len(v) == 3544:
                found.append((k, name, len(v), 'EXACT 3544'))
            elif v and isinstance(v[0], dict) and 'id' in v[0] and len(v) > 1500:
                ids = {str(r.get('id')) for r in v}
                ov = len(ids & served)
                found.append((k, name, len(v), 'ids overlapping io: %d' % ov))
print('candidate index arrays in the payload:')
for f in found:
    print('   ', f)

x = load('x')
print('x family keys:', list(x)[:5], 'types', {k: type(v).__name__ for k, v in list(x.items())[:5]})
