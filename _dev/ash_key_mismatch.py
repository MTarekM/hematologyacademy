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
        continue
s_pack = fam['s']

# every ash row across the packs, with its pack name
rows = []
for k, v in s_pack.items():
    if not re.match(r'data/imgsbaAsh\d+$', k):
        continue
    for lst in v.values():
        if isinstance(lst, list):
            for o in lst:
                rows.append((k, o))
print('ash rows total', len(rows))
by_id = collections.defaultdict(list)
for k, o in rows:
    by_id[str(o.get('id'))].append((k, o.get('qn')))

# io ids
s = open(ROOT + '/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
m = re.search(r',io=\[', s)
start = s.index('[', m.start())
depth = 0
for j in range(start, len(s)):
    if s[j] == '[':
        depth += 1
    elif s[j] == ']':
        depth -= 1
        if depth == 0:
            break
io = set(re.findall(r'id:"([^"]+)"', s[start:j + 1]))

# served table ash keys
i = s.index('var haMorphReports=')
t0 = s.index('{', i)
depth = 0
for j2 in range(t0, len(s)):
    if s[j2] == '{':
        depth += 1
    elif s[j2] == '}':
        depth -= 1
        if depth == 0:
            break
table = json.loads(s[t0:j2 + 1])
ash_keys = [k for k in table if k.startswith('ash:')]
print('ash table keys', len(ash_keys))

card_keys = set()
for k, o in rows:
    if str(o.get('id')) in io:
        card_keys.add('ash:%s:%s' % (o.get('id'), o.get('qn')))
print('ash card keys', len(card_keys))
print('table keys on a card:', len([k for k in ash_keys if k in card_keys]))
miss = [k for k in ash_keys if k not in card_keys]
print('table keys NOT on a card:', len(miss))
for k in miss[:8]:
    _, iid, qn = k.split(':')
    print('   %s | id in packs: %s | qns for that id: %s | id in io: %s'
          % (k, iid in by_id, by_id.get(iid, [])[:3], iid in io))
