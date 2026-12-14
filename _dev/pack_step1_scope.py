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
print('pack rows', len(rows), 'top type', type(d).__name__)
print('step distribution', dict(collections.Counter(str(r.get('step')) for r in rows)))

step1 = {str(r['id']): r for r in js(fetch('step1-8edc3281.js'))}
pack1 = {str(r['id']): r for r in rows if str(r.get('step')) == '1'}
print('pack step1 rows', len(pack1), 'ids', sorted(pack1)[:6])
print('of those, present in the served step1 plaintext:', sum(1 for i in pack1 if i in step1))
diffs = []
for i in sorted(pack1):
    if i not in step1:
        continue
    bad = [f for f in F if json.dumps(pack1[i].get(f), sort_keys=True) != json.dumps(step1[i].get(f), sort_keys=True)]
    if bad:
        diffs.append((i, bad))
print('pack step1 rows differing from the plaintext:', len(diffs))
for i, bad in diffs[:5]:
    print('   ', i, bad)
missing = [i for i in pack1 if i not in step1]
print('pack step1 ids absent from the plaintext:', len(missing), missing[:5])

# step 3 has no plaintext of its own: confirm
print('step3 rows in pack', sum(1 for r in rows if str(r.get('step')) == '3'))
print('sample step3 id', [r['id'] for r in rows if str(r.get('step')) == '3'][:3])
