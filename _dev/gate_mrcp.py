#!/usr/bin/env python3
"""Gate the served MRCP bank by system, one run per system, part 1 and part 2 separately."""
import base64, gzip, hashlib, json, os, re, subprocess, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads'
GATE = os.path.join(ROOT, 'gate_band-v7.96n58-provenance-order-2026-12-13.py')
WRAP = os.path.join(ROOT, 'run_gate-2026-12-12-w16.py')
STORE = os.path.join(ROOT, 'pages_5dd610cd.json')
HEAD = os.path.join(ROOT, 'head-5dd610cd.json')

part = sys.argv[1]
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 3
key = base64.b64decode(open(KEY).read().strip())
meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
r = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
blob = urllib.request.urlopen(SITE + r['n']).read()
rows = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(r['iv']), blob, None)))
sel = [x for x in rows if str(x.get('part')) == part]
from collections import Counter
sysc = Counter(str(x.get('system')) for x in sel)
env = dict(os.environ, STORE_HEAD_JSON=HEAD)
done = 0
for sy, n in sysc.most_common():
    if done >= limit:
        break
    items = [x for x in sel if str(x.get('system')) == sy]
    slug = ('mrcp%s_%s' % (part, re.sub(r'[^a-z0-9]+', '_', sy.lower())))[:40]
    p = '/tmp/bank_%s.json' % slug
    json.dump(items, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    sha = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
    log = '/tmp/gate_%s.log' % slug
    with open(log, 'w', encoding='utf-8') as fh:
        rc = subprocess.call([sys.executable, WRAP, GATE, p, STORE,
                              '--family', 'mrcp_part%s' % part, '--served-form',
                              '--expect-served-sha', sha, '--max-url-fetches', '0'],
                             stdout=fh, stderr=subprocess.STDOUT, env=env, timeout=300)
    v = ''
    for line in open(log, encoding='utf-8'):
        if '-- VERDICT:' in line:
            v = line.strip()[:120]
    print('%-40s %4d rc=%d %s' % (slug[:40], len(items), rc, v))
    done += 1
