import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)


def load(k):
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in groups[k])
    return json.loads(gzip.decompress(buf))


text = open(ROOT + '/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
m = re.search(r',io=\[', text)
start = text.index('[', m.start())
d = 0
for j in range(start, len(text)):
    if text[j] == '[':
        d += 1
    elif text[j] == ']':
        d -= 1
        if d == 0:
            break
io_ids = re.findall(r'id:"([^"]+)"', text[start:j + 1])
io = set(io_ids)

# every id anywhere in the payload
allids = set()
where = collections.defaultdict(set)
for fam in ('s', 'd', 'l', 'x'):
    try:
        fv = load(fam)
    except Exception:
        continue
    for k, obj in fv.items():
        lists = []
        if isinstance(obj, dict):
            lists = [(k + '.' + f, v) for f, v in obj.items() if isinstance(v, list)]
        elif isinstance(obj, list):
            lists = [(k, obj)]
        for name, v in lists:
            if v and isinstance(v[0], dict):
                for r in v:
                    if 'id' in r:
                        allids.add(str(r['id']))
                        where[str(r['id'])].add(name.split('.')[0])

# pool rows (gr packs)
gr = ['data/imgsbaAsh21'] + ['data/imgsbaAsh%d' % n for n in range(20, 0, -1)] + ['data/imgsbaHbh'] + ['data/imgsba%d' % n for n in range(1, 39)]
s = load('s')
pool = set()
for p in gr:
    dd = s.get(p)
    if not dd:
        continue
    lst = [v for v in dd.values() if isinstance(v, list)][0]
    for o in lst:
        pool.add(str(o.get('id')))

no_pool = sorted(io - pool)
print('io ids %d, pool ids %d, io ids with no pool row: %d' % (len(io), len(pool), len(no_pool)))
in_payload_elsewhere = [i for i in no_pool if i in allids]
print('   of those, present somewhere else in the payload: %d' % len(in_payload_elsewhere))
cnt = collections.Counter()
for i in in_payload_elsewhere:
    for w in where[i]:
        cnt[w] += 1
print('   where:', dict(cnt.most_common(6)))
print('   absent from the payload entirely: %d' % (len(no_pool) - len(in_payload_elsewhere)))
print('   examples absent:', [i for i in no_pool if i not in allids][:5])
print('   examples elsewhere:', in_payload_elsewhere[:5])
