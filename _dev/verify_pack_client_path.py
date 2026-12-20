import base64, gzip, hashlib, json, subprocess

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def fetch(name):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/v.bin', '-w', '%{http_code}', BASE + name],
                       capture_output=True)
    return r.stdout.decode().strip(), open('/tmp/v.bin', 'rb').read()


code, mraw = fetch('meta.json')
meta = json.loads(mraw)
print('meta.json', code, len(mraw), 'B')
for k in ('c:ug-items', 'c:mrcp-items'):
    p = [x for x in meta['files'] if x['k'] == k][0]
    print('  %-12s part %s sz %d h %s iv %s' % (k, p['n'], p['sz'], p['h'][:16], p['iv']))

p = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
code, raw = fetch(p['n'])
print()
print('NEW PART', p['n'], 'HTTP', code, len(raw), 'B sha256', hashlib.sha256(raw).hexdigest())
print('  h in meta matches bytes:', hashlib.sha256(raw).hexdigest() == p['h'], '| sz matches:', len(raw) == p['sz'])
iv = base64.b64decode(p['iv'])
print('  iv bytes', len(iv))
plain = AESGCM(KEY).decrypt(iv, raw, None)
print('  AESGCM decrypt ok, gzip bytes', len(plain))
data = gzip.decompress(plain)
print('  gunzip ok, json bytes', len(data))
rows = json.loads(data)
print('  JSON.parse ok, top type', type(rows).__name__, 'rows', len(rows))
ok = [r for r in rows if isinstance(r.get('options'), list) and r['options']]
print('  rows with a parseable options array:', len(ok))
print('  options total', sum(len(r['options']) for r in ok))
import collections
print('  step counts', dict(collections.Counter(str(r.get('step')) for r in rows)))
print('  every row has an id:', all(r.get('id') for r in rows))

code, old = fetch('a99fa003604990b9.bin')
print()
print('OLD PART a99fa003604990b9.bin HTTP', code, len(old), 'B sha256', hashlib.sha256(old).hexdigest()[:16])
if code == '200':
    oplain = AESGCM(KEY).decrypt(base64.b64decode('w/TNN9cMsysp71iw'), old, None)
    orows = json.loads(gzip.decompress(oplain))
    print('  still decrypts with its recorded iv, rows', len(orows))
