import base64, collections, gzip, json, re, subprocess
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
F = ('stem', 'ask', 'options', 'answer', 'explanation', 'chapter', 'topic', 'source')


def fetch(n):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '100', '-o', '/tmp/pk.bin', BASE + n], capture_output=True)
    return open('/tmp/pk.bin', 'rb').read()


def js(b):
    t = b.decode('utf-8')
    return json.loads(t[t.index('['):t.rindex(']') + 1])


meta = json.loads(fetch('meta.json'))
part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
d = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), fetch(part['n']), None)))
rows = d if isinstance(d, list) else [v for v in d.values() if isinstance(v, list)][0]
pack = {str(r['id']): r for r in rows if str(r.get('step')) == '2CK'}
idx = fetch('index.html').decode('utf-8', 'replace')
cur = {str(r['id']): r for r in js(fetch(re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', idx)[0]))}
prev = {str(r['id']): r for r in js(fetch('s2data-66cd424b.js'))}


def diff(a, b):
    return [f for f in F if json.dumps(a.get(f), sort_keys=True) != json.dumps(b.get(f), sort_keys=True)]


neither = [i for i in sorted(set(pack) & set(cur)) if diff(pack[i], cur[i]) and (i not in prev or diff(pack[i], prev[i]))]
print('neither count', len(neither))
c = collections.Counter()
for i in neither:
    c.update(diff(pack[i], prev[i]) if i in prev else ['<no prev>'])
print('fields differing pack vs previous among those:', dict(c))
for i in neither[:2]:
    print('---', i)
    for f in ('options', 'topic'):
        print('  pack %s: %s' % (f, str(pack[i].get(f))[:110]))
        print('  curr %s: %s' % (f, str(cur[i].get(f))[:110]))
        print('  prev %s: %s' % (f, str(prev[i].get(f))[:110]) if i in prev else '  prev: absent')
