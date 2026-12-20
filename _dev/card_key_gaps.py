import base64, collections, gzip, json, re, csv

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
text = open(ROOT + '/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
i = text.index('var haMorphReports=')
t0 = text.index('{', i)
depth = 0
for j in range(t0, len(text)):
    if text[j] == '{':
        depth += 1
    elif text[j] == '}':
        depth -= 1
        if depth == 0:
            break
table = json.loads(text[t0:j + 1])

m = re.search(r',io=\[', text)
i0 = text.index('[', m.start())
depth = 0
for j in range(i0, len(text)):
    if text[j] == '[':
        depth += 1
    elif text[j] == ']':
        depth -= 1
        if depth == 0:
            break
io = set(re.findall(r'id:"([^"]+)"', text[i0:j + 1]))

rows = list(csv.DictReader(open('/downloads/morphology-card-keys-2026-12-14.csv')))
card_keys = {r['derived_key'] for r in rows if r['derived_key']}

ash_keys = [k for k in table if k.startswith('ash:')]
miss = [k for k in ash_keys if k not in card_keys]
inio = [k for k in miss if k.split(':')[1] in io]
notinio = [k for k in miss if k.split(':')[1] not in io]
print('ash table keys %d | no card %d | of those id in io %d | id not in io %d'
      % (len(ash_keys), len(miss), len(inio), len(notinio)))
print('examples id-not-in-io:', notinio[:4])
print('examples id-in-io-but-no-card:', inio[:4])

# for the id-in-io ones, what qn do the pool rows carry for that id?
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
s_pack = fam['s']
qns = collections.defaultdict(set)
for p, d in s_pack.items():
    for lst in d.values():
        if isinstance(lst, list) and lst and isinstance(lst[0], dict) and 'qn' in lst[0]:
            for o in lst:
                qns[str(o.get('id'))].add(str(o.get('qn')))
for k in inio[:6]:
    print('   %s -> pool qns for that id: %s' % (k, sorted(qns.get(k.split(':')[1], []))[:5]))

other = [k for k in table if not re.match(r'(ash|bca|bly|bmy|cha):', k)]
print('other keys with no card:', [k for k in other if k not in card_keys])
deckless = [r for r in rows if r['pool'] == 'deck' and not r['derived_key']]
print('deck cards with no key:', deckless)
print('ash cards carrying a key: %d of %d' % (sum(1 for r in rows if r['pool'] == 'ash' and r['derived_key']),
                                              sum(1 for r in rows if r['pool'] == 'ash')))
