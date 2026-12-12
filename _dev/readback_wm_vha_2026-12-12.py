#!/usr/bin/env python3
"""Read the SERVED site back for the gl-wm + gl-vha publish and prove containment against the previous payload."""
import base64, gzip, hashlib, json, subprocess, time, collections, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

B = 'https://mtarekm.github.io/hematologyacademy/'
K = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
ROOT = '/downloads/z299'
NEW = ['gl-wm', 'gl-vha']
PRINTS = {'dl:gl-wm.pdf': '/downloads/print-gl-wm-525b71d5.pdf',
          'dl:gl-vha.pdf': '/downloads/print-gl-vha-788ede45.pdf'}

def get(p):
    r = subprocess.run(['curl','-sS','-m','60','-w','\n%{http_code}',B+p+'?cb=%d'%int(time.time()*1000)], capture_output=True)
    body = r.stdout.rsplit(b'\n',1)
    return body[0], (body[1].decode() if len(body)>1 else '?')

def prev_payload():
    meta = json.loads(subprocess.run(['git','-C',ROOT,'show','HEAD~1:meta.json'],capture_output=True,text=True).stdout)
    plain = b''
    for f in meta['files']:
        if f['k']=='d':
            plain += AESGCM(K).decrypt(base64.b64decode(f['iv']), open(ROOT+'/'+f['n'],'rb').read(), None)
    return json.loads(gzip.decompress(plain))

idx, code = get('index.html')
print('index.html  HTTP %s  md5 %s  entry named: %s' % (code, hashlib.md5(idx).hexdigest(), [t for t in idx.decode('utf8','ignore').split('"') if t.startswith('assets/index-')][:1]))

for attempt in range(12):
    mraw, code = get('meta.json')
    meta = json.loads(mraw)
    dl = {f['k']: f for f in meta['files'] if f['k'].startswith('dl:')}
    if not all(k in dl for k in PRINTS):
        print('meta.json does not name both new prints yet (attempt %d)' % attempt); time.sleep(20); continue
    plain = b''; ok = True
    for f in [x for x in meta['files'] if x['k']=='d']:
        b, c = get(f['n'])
        if c != '200' or len(b) < 1000:
            print('  part %s -> HTTP %s %d B' % (f['n'], c, len(b))); ok = False; break
        plain += AESGCM(K).decrypt(base64.b64decode(f['iv']), b, None)
    if not ok:
        print('attempt %d: parts not ready, waiting' % attempt); time.sleep(20); continue
    served = json.loads(gzip.decompress(plain))
    L = served['data/lectures']['LECTURES']
    keys = {x['key'] for x in L}
    if not all(k in keys for k in NEW):
        print('attempt %d: payload still has %d records, new pages not live yet' % (attempt, len(L))); time.sleep(20); continue
    print('\nSERVED  records %d' % len(L))
    c = collections.Counter((str(x.get('grp')), str(x.get('subg') or '')) for x in L)
    print('Guidelines %d | Lymphomas %d | Thrombosis and haemostasis %d'
          % (sum(v for k,v in c.items() if k[0]=='Guidelines'), c[('Guidelines','Lymphomas')], c[('Guidelines','Thrombosis and haemostasis')]))
    for k in NEW:
        x = [y for y in L if y['key']==k][0]
        print('  %-8s sections %2d  name %r  subg %r' % (k, len(x.get('sections') or []), x.get('name'), x.get('subg')))
    # prints: served bytes must be the exact PDFs the lane printed
    for k, p in PRINTS.items():
        b, code = get(dl[k]['n'])
        raw = open(p,'rb').read()
        print('  %-16s served %d B sha %s | print %d B sha %s | %s'
              % (k, len(b), hashlib.sha256(b).hexdigest()[:16], len(raw), hashlib.sha256(raw).hexdigest()[:16],
                 'MATCH' if hashlib.sha256(b).hexdigest()==hashlib.sha256(raw).hexdigest() else 'MISMATCH'))
    # containment: served minus the two new records must be byte-identical to the previous payload's array
    P = prev_payload()
    PL = P['data/lectures']['LECTURES']
    stripped = [x for x in L if x['key'] not in NEW]
    ser = lambda a: json.dumps(a, ensure_ascii=False, sort_keys=True)
    print('\nCONTAINMENT  previous %d records, served %d, served-minus-new %d, byte-identical: %s'
          % (len(PL), len(L), len(stripped), ser(stripped)==ser(PL)))
    if ser(stripped) != ser(PL):
        a, b = ser(stripped), ser(PL)
        print('  first difference at byte', next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y), min(len(a),len(b))))
    # everything else in the payload untouched
    other = [k for k in served if k!='data/lectures']
    print('CONTAINMENT  other payload banks identical: %s (%d banks)' % (all(ser(served[k])==ser(P[k]) for k in other), len(other)))
    sys.exit(0)
print('gave up waiting'); sys.exit(1)
