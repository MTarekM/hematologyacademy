import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
FILE = '/downloads/ash-pool-rows-2026-12-14-abe44d64.json'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)
fam = {}
for k, ps in groups.items():
    try:
        buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
        fam[k] = json.loads(gzip.decompress(buf))
    except Exception:
        pass
s = fam['s']
text = open(ROOT + '/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
m = re.search(r',io=\[', text)
i0 = text.index('[', m.start())
d = 0
for j in range(i0, len(text)):
    if text[j] == '[':
        d += 1
    elif text[j] == ']':
        d -= 1
        if d == 0:
            break
io = set(re.findall(r'id:"([^"]+)"', text[i0:j + 1]))
i = text.index('var haMorphReports=')
t0 = text.index('{', i)
d = 0
for j2 in range(t0, len(text)):
    if text[j2] == '{':
        d += 1
    elif text[j2] == '}':
        d -= 1
        if d == 0:
            break
table = json.loads(text[t0:j2 + 1])

gr = ['data/imgsbaAsh21'] + ['data/imgsbaAsh%d' % n for n in range(20, 0, -1)] + ['data/imgsbaHbh'] + ['data/imgsba%d' % n for n in range(1, 39)]
rows = []
for p in gr:
    dd = s.get(p)
    if not dd:
        print('missing', p)
        continue
    lst = [v for v in dd.values() if isinstance(v, list)][0]
    for o in lst:
        rows.append((p, str(o.get('id')), str(o.get('qn')), 'ash:%s:%s' % (o.get('id'), o.get('qn'))))

lane = json.load(open(FILE))
if isinstance(lane, dict):
    lane = lane.get('rows') or lane.get('pool_rows') or lane.get('items')

pool_keys = {r[3] for r in rows}
lane_keys = {r['key'] for r in lane}
only_pool = sorted(pool_keys - lane_keys)
pref = collections.Counter()
for k in only_pool:
    q = k.split(':', 2)[2]
    pref[q if not q[:1].isdigit() else q[:3]] += 1
print('pool-only keys %d, by qn series: %s' % (len(only_pool), dict(pref)))

# qn collisions: same qn, different id
by_qn = collections.defaultdict(set)
for p, iid, qn, k in rows:
    by_qn[qn].add(iid)
coll = {q: v for q, v in by_qn.items() if len(v) > 1}
print('qn values shared by more than one id: %d' % len(coll))
for q, v in list(coll.items())[:3]:
    print('   qn', q, 'ids', sorted(v)[:4])

# where do the lane's 799 rows live
print('lane 799-row packs:', dict(collections.Counter(r['pack'] for r in lane if str(r['qn']).startswith('799'))))
# unreachable served keys: pack of their row
packof = {r[3]: r[0] for r in rows}
unreach = [k for k in table if k.startswith('ash:') and k.split(':')[1] not in io]
print('served ash keys with no card %d, packs: %s' % (len(unreach), dict(collections.Counter(packof.get(k) for k in unreach))))
# do those rows appear in a second pack whose id IS in the index? (i.e. is the image reachable under another key)
idpack = collections.defaultdict(list)
for p, iid, qn, k in rows:
    idpack[iid].append((p, qn, iid in io))
alt = [k for k in unreach if any(flag for _, _, flag in idpack[k.split(':')[1]])]
print('of those, images reachable under another key: %d' % len(alt))
print('packs of the 500 pool-only rows:', dict(collections.Counter(packof.get(k) for k in only_pool)))
