import base64, gzip, json, urllib.request, collections, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
raw = urllib.request.urlopen('https://mtarekm.github.io/hematologyacademy/1145443b0474ad36.bin').read()
rows = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode('zLjtnyfYxXyKa/FF'), raw, None)))

SPELLED = 'national institute for health and care excellence'


def isnice(x):
    b = json.dumps({k: x.get(k) for k in ('source', 'source_url', 'source_page', 'source_rec', 'fact_source')},
                   ensure_ascii=False).lower()
    return 'nice' in b or SPELLED in b


nice = [r for r in rows if isnice(r)]
print('NICE rows (incl spelled out):', len(nice), 'by part', dict(collections.Counter(str(r.get('part')) for r in nice)))
print('by chapter', dict(collections.Counter(str(r.get('chapter')) for r in nice)))


def parts(r):
    return [p.strip() for p in re.split(r';', str(r.get('source') or '')) if p.strip()]


def is_nice_part(p):
    l = p.lower()
    return 'nice' in l or SPELLED in l


multi = [r for r in nice if any(not is_nice_part(p) for p in parts(r))]
print('with a non-NICE source named:', len(multi), '| NICE-only:', len(nice) - len(multi))
print('by chapter multi/total:', {ch: (sum(1 for r in multi if str(r.get('chapter')) == ch),
                                      sum(1 for r in nice if str(r.get('chapter')) == ch))
                                  for ch in ['academy', 'onexamination', 'passmedicine', 'pastest']})
fam = collections.Counter()
for r in multi:
    for p in parts(r):
        if not is_nice_part(p):
            fam[p[:60]] += 1
print('distinct non-NICE source strings:', len(fam))
for k, v in fam.most_common(12):
    print('   %-60s %d' % (k, v))
