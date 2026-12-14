import base64, collections, gzip, json, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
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

gr = ['data/imgsbaAsh%d' % n for n in range(20, 0, -1)] + ['data/imgsbaHbh'] + ['data/imgsba%d' % n for n in range(1, 39)]
rowkeys = set()
rowid = collections.defaultdict(list)
for p in gr:
    dd = s.get(p)
    if not dd:
        continue
    lst = [v for v in dd.values() if isinstance(v, list)][0]
    for o in lst:
        rowkeys.add('ash:%s:%s' % (o.get('id'), o.get('qn')))
        rowid[str(o.get('id'))].append((p, o.get('qn')))

ashkeys = [k for k in table if k.startswith('ash:')]
miss = [k for k in ashkeys if k not in rowkeys]
inpacks = [k for k in miss if k.split(':')[1] in rowid]
notin = [k for k in miss if k.split(':')[1] not in rowid]
print('ash table keys %d | not a row key %d | id present in a pack %d | id in no pack %d'
      % (len(ashkeys), len(miss), len(inpacks), len(notin)))
for k in inpacks[:3]:
    print('   id-in-pack, qn differs:', k, rowid[k.split(':')[1]][:2])
for k in notin[:3]:
    print('   id in no pack:', k)
print('table ash keys that are a row key:', sum(1 for k in ashkeys if k in rowkeys))
