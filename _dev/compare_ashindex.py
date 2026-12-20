import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)
ps = groups['d']
buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
d = json.loads(gzip.decompress(buf))
payload = d['morph/ashindex']['ashIndex']
print('payload morph/ashindex rows %d' % len(payload))
print('payload row sample:', {k: str(v)[:60] for k, v in payload[0].items()})
print('payload distinct ids %d' % len({str(r['id']) for r in payload}))


def io_of(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r',io=\[', text)
    if not m:
        return None, text
    start = text.index('[', m.start())
    depth = 0
    for j in range(start, len(text)):
        if text[j] == '[':
            depth += 1
        elif text[j] == ']':
            depth -= 1
            if depth == 0:
                break
    seg = text[start:j + 1]
    ids = re.findall(r'id:"([^"]+)"', seg)
    return ids, text


ids_served, text = io_of(ROOT + '/assets/app-8aa95b89ffcb5f1b.js')
ids_prev, _ = io_of(ROOT + '/preview/assets/app-C3REAaR_.js')
print('served io ids %d distinct %d' % (len(ids_served), len(set(ids_served))))
print('preview io ids %s' % (len(ids_prev) if ids_prev else 'not found'))

A, B = set(ids_served), {str(r['id']) for r in payload}
print('served io %d, payload %d, both %d, served-only %d, payload-only %d'
      % (len(A), len(B), len(A & B), len(A - B), len(B - A)))

lane = json.load(open('/downloads/ash-pool-rows-2026-12-14-abe44d64.json'))
if isinstance(lane, dict):
    lane = lane.get('rows') or lane.get('pool_rows') or lane.get('items')
lane_ids = {str(r['id']) for r in lane}
print('lane distinct ids %d' % len(lane_ids))
print('lane ids in served io %d | in payload index %d' % (len(lane_ids & A), len(lane_ids & B)))

# do the payload rows carry fields io does not?
print('payload fields:', sorted(payload[0].keys()))
m2 = re.search(r',io=\[\{', text)
print('served io first row fields:', re.findall(r'(\w+):', text[m2.start():m2.start() + 400])[:12])

# how many payload rows have each field non-empty
for f in ('u', 'k', 'o'):
    n = sum(1 for r in payload if r.get(f))
    print('   payload rows with non-empty %s: %d' % (f, n))

# chunk references to ashindex
for mm in re.finditer(r'ashindex|ashIndex', text):
    print('chunk ref at', mm.start(), repr(text[max(0, mm.start() - 120):mm.start() + 120]))
