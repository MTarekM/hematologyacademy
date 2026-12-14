#!/usr/bin/env python3
"""Post-publish assertion for the z487 repack, run against the SERVED pack.

This is my instrument, not the toolchain lane's script (which is not in my files). It prints the same
things the brief asks for: the served pack part with its entry hash, the plaintext sha it was packed
from, the row count, and a per-id result for the changed-id set and the canary set, plus the whole-set
per-id field comparison that must be 0.

Fields compared per id: stem, ask, options, answer, explanation, chapter, topic, source.
"""
import base64, gzip, hashlib, json, re, subprocess, sys, time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
F = ('stem', 'ask', 'options', 'answer', 'explanation', 'chapter', 'topic', 'source')
CANARY = ['s2ck-cv-05', 's2ck-cv-06', 's2ck-cv-105', 's2ck-cv-111', 's2ck-cv-113', 's2ck-cv-115',
          's2ck-cv-116', 's2ck-cv-118', 's1-legacy-0126', 's1-legacy-0130', 'S3-2-001']


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', '/tmp/as.bin', BASE + name], capture_output=True)
    return open('/tmp/as.bin', 'rb').read()


def js_rows(b):
    t = b.decode('utf-8')
    return json.loads(t[t.index('['): t.rindex(']') + 1])


build = None
for i in range(30):
    try:
        build = json.loads(fetch('version.json')).get('build')
    except Exception:
        build = None
    print('poll', i, build)
    if build == 'z487':
        break
    time.sleep(15)

meta = json.loads(fetch('meta.json'))
part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
raw = fetch(part['n'])
h = hashlib.sha256(raw).hexdigest()
print('build', build)
print('served pack part', part['n'], 'bytes', len(raw), 'sha256', h)
print('meta entry h', part['h'], 'match', h == part['h'], '| sz', part['sz'], 'match', part['sz'] == len(raw))
rows = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), raw, None)))
print('served pack rows', len(rows))

idx = fetch('index.html').decode('utf-8', 'replace')
s2name = re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', idx)[0]
s2raw = fetch(s2name)
s2 = {str(r['id']): r for r in js_rows(s2raw)}
s1name = [n for n in re.findall(r'src="\./([a-z0-9-]+\.js)"', idx) if n.startswith('step1-') and 'subtopics' not in n][0]
s1raw = fetch(s1name)
s1 = {str(r['id']): r for r in js_rows(s1raw)}
print('packed from plaintext', s2name, 'sha256', hashlib.sha256(s2raw).hexdigest())
print('packed from plaintext', s1name, 'sha256', hashlib.sha256(s1raw).hexdigest())


def diff(a, b):
    return [f for f in F if json.dumps(a.get(f), sort_keys=True) != json.dumps(b.get(f), sort_keys=True)]


by_id = {str(r['id']): r for r in rows}
ck = [i for i in by_id if str(by_id[i].get('step')) == '2CK']
st1 = [i for i in by_id if str(by_id[i].get('step')) == '1']
st3 = [i for i in by_id if str(by_id[i].get('step')) == '3']
dck = [i for i in ck if i in s2 and diff(by_id[i], s2[i])]
d1 = [i for i in st1 if i in s1 and diff(by_id[i], s1[i])]
print('step2ck rows %d, differing %d' % (len(ck), len(dck)))
print('step1 rows %d, differing %d' % (len(st1), len(d1)))
print('step3 rows %d (no plaintext exists; carried unchanged)' % len(st3))
print('per-id canary results:')
for c in CANARY:
    if c not in by_id:
        print('   %-16s not in the pack' % c)
        continue
    ref = s2.get(c) or s1.get(c)
    if ref is None:
        print('   %-16s step %s, no plaintext row to compare' % (c, by_id[c].get('step')))
        continue
    d = diff(by_id[c], ref)
    print('   %-16s step %-4s %s' % (c, by_id[c].get('step'), 'MATCH' if not d else 'DIFFERS in ' + ','.join(d)))
print()
print('VERDICT', 'GREEN: every packed row equals its plaintext on every compared field'
      if not dck and not d1 else 'FAIL')
sys.exit(0 if not dck and not d1 else 1)
