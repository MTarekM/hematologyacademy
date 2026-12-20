#!/usr/bin/env python3
"""Read the served site back for 9f343e0 (six lectures + one pull) and 52eeb0a (gl-platelet-50)."""
import base64, gzip, hashlib, json, subprocess, time, collections, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

B = 'https://mtarekm.github.io/hematologyacademy/'
K = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
ROOT = '/downloads/z299'
NEW6 = ['anticoagulantreversal', 'methb', 'cerebralvenousthrombosis', 'coldagglutinindisease', 'oncologicalemergencies', 'adultvwd']
PULL = 'methemoglobinemia'
GL = 'gl-platelet-50'
PRINTS = {
 'dl:md-anticoagulantreversal.pdf': '/downloads/print-anticoagulantreversal-2026-12-12-v1-60c639f6.pdf',
 'dl:md-methb.pdf': '/downloads/print-methb-2026-12-12-v1-b986c895.pdf',
 'dl:md-cerebralvenousthrombosis.pdf': '/downloads/print-cerebralvenousthrombosis-2026-12-12-v1-c163ffd6.pdf',
 'dl:md-coldagglutinindisease.pdf': '/downloads/print-coldagglutinindisease-2026-12-12-v1-bab3606b.pdf',
 'dl:md-oncologicalemergencies.pdf': '/downloads/print-oncologicalemergencies-2026-12-12-v1-881c75bf.pdf',
 'dl:md-adultvwd.pdf': '/downloads/print-adultvwd-2026-12-12-v1-20c32ed1.pdf',
 'dl:gl-platelet-50.pdf': '/downloads/print-gl-platelet-50-d451a717.pdf',
}


def get(p):
    r = subprocess.run(['curl', '-sS', '-m', '60', '-w', '\n%{http_code}', B + p + '?cb=%d' % int(time.time() * 1000)], capture_output=True)
    b = r.stdout.rsplit(b'\n', 1)
    return b[0], (b[1].decode() if len(b) > 1 else '?')


def tree_payload(rev):
    meta = json.loads(subprocess.run(['git', '-C', ROOT, 'show', rev + ':meta.json'], capture_output=True, text=True).stdout)
    plain = b''
    for f in meta['files']:
        if f['k'] == 'd':
            plain += AESGCM(K).decrypt(base64.b64decode(f['iv']), open(ROOT + '/' + f['n'], 'rb').read(), None)
    return json.loads(gzip.decompress(plain))


def pdfpages(p):
    out = subprocess.run(['pdfinfo', p], capture_output=True, text=True).stdout
    return int(out.split('Pages:')[1].split()[0])


ser = lambda a: json.dumps(a, ensure_ascii=False, sort_keys=True)
for attempt in range(5):
    mraw, code = get('meta.json')
    meta = json.loads(mraw)
    dl = {f['k']: f for f in meta['files'] if f['k'].startswith('dl:')}
    if not all(k in dl for k in PRINTS):
        print('attempt %d: meta.json does not name all seven new prints yet' % attempt); time.sleep(18); continue
    plain = b''; ok = True
    for f in [x for x in meta['files'] if x['k'] == 'd']:
        b, c = get(f['n'])
        if c != '200' or len(b) < 1000:
            print('  part %s HTTP %s %d B' % (f['n'], c, len(b))); ok = False; break
        plain += AESGCM(K).decrypt(base64.b64decode(f['iv']), b, None)
    if not ok:
        print('attempt %d: parts not ready' % attempt); time.sleep(18); continue
    S = json.loads(gzip.decompress(plain)); L = S['data/lectures']['LECTURES']; keys = [x['key'] for x in L]
    if not all(k in keys for k in NEW6 + [GL]):
        print('attempt %d: %d records, new pages not live yet' % (attempt, len(L))); time.sleep(18); continue
    print('SERVED records %d' % len(L))
    c = collections.Counter((str(x.get('grp')), str(x.get('subg') or '')) for x in L)
    print('Guidelines %d | How I Treat %d | Adult haematology / Classical %d | / Malignant %d'
          % (sum(v for k, v in c.items() if k[0] == 'Guidelines'), c[('Guidelines', 'How I Treat')],
             c[('Adult haematology', 'Classical')], c[('Adult haematology', 'Malignant')]))
    print('methemoglobinemia still served: %s | methb served: %s' % (PULL in keys, 'methb' in keys))
    for k in NEW6 + [GL]:
        x = [y for y in L if y['key'] == k][0]
        print('  %-26s %2d sections  %r' % (k, len(x.get('sections') or []), (x.get('title') or x.get('name'))[:78]))
    for k, p in PRINTS.items():
        b, code = get(dl[k]['n']); raw = open(p, 'rb').read()
        dec = AESGCM(K).decrypt(base64.b64decode(dl[k]['iv']), b, None)
        print('  %-40s %2d pages %8d B  %s' % (k, pdfpages(p), len(dec), 'MATCH' if dec == raw else 'MISMATCH'))
    P1 = tree_payload('9f343e0')
    s1 = [x for x in L if x['key'] != GL]
    print('\nCONTAINMENT gl-platelet-50: served minus it == payload at 9f343e0: %s (%d records)'
          % (ser(s1) == ser(P1['data/lectures']['LECTURES']), len(s1)))
    P0 = tree_payload('524e22c')
    L0 = P0['data/lectures']['LECTURES']
    idx = [i for i, x in enumerate(L0) if x['key'] == PULL]
    back = [x for x in s1 if x['key'] not in NEW6]
    if idx:
        back.insert(idx[0], L0[idx[0]])
    print('CONTAINMENT six lectures: served minus the six, with %s re-inserted at index %s == payload at 524e22c: %s (%d records)'
          % (PULL, idx, ser(back) == ser(L0), len(back)))
    other = [k for k in S if k != 'data/lectures']
    print('CONTAINMENT other banks untouched since 524e22c: %s (%d banks)' % (all(ser(S[k]) == ser(P0[k]) for k in other), len(other)))
    sys.exit(0)
print('gave up'); sys.exit(1)
