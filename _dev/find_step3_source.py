import base64, collections, gzip, json, os, re, subprocess
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open(ROOT + '/meta.json'))
groups = collections.defaultdict(list)
for x in meta['files']:
    groups[x['k']].append(x)

# 1. does any served payload family hold rows with step 3?
print('scanning every payload family for rows whose step is 3 ...')
for fam, ps in sorted(groups.items()):
    try:
        buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(os.path.join(ROOT, p['n']), 'rb').read(), None) for p in ps)
        d = json.loads(gzip.decompress(buf))
    except Exception:
        continue
    lists = []
    if isinstance(d, list):
        lists = [(fam, d)]
    elif isinstance(d, dict):
        lists = [(fam + '.' + k, v) for k, v in d.items() if isinstance(v, list)]
    for name, v in lists:
        if v and isinstance(v[0], dict) and 'step' in v[0]:
            c = collections.Counter(str(r.get('step')) for r in v)
            if c.get('3'):
                print('   %-40s rows %d step3 %d' % (name, len(v), c.get('3')))

# 2. any file in the repo or downloads mentioning a step 3 id
print()
print('grep for a Step 3 id in text files (repo and /downloads, first hits):')
hits = subprocess.run(['bash', '-lc',
                       "grep -rl 'S3-2-001' /downloads/z299 /downloads --include='*.json' --include='*.py' --include='*.md' --include='*.js' --include='*.txt' 2>/dev/null | head -12"],
                      capture_output=True, text=True)
print(hits.stdout or '(none)')

# 3. does any _dev script mention step 3 packing
print('files in _dev mentioning step 3:')
h2 = subprocess.run(['bash', '-lc', "grep -rl -i 'step3\\|step 3\\|S3-' /downloads/z299/_dev 2>/dev/null | head -12"], capture_output=True, text=True)
print(h2.stdout or '(none)')
