#!/usr/bin/env python3
"""assert_two_copies: the encrypted pack and the plaintext chunk must agree on the items they share.

WHY. At z677 the c:ug-items pack sat at +0 delta with the same name while the plaintext s2data
chunk moved 7,750 B. The question tab reads the pack; __poolExtra builds its pool from the
chunk. A fold that moves one and not the other has published half a bank, and every check that
reads only one copy agrees with itself.

WHAT IT DOES. Decrypts the served c:ug-items part and parses the served s2data chunk named by
the served index.html, both from the origin with a cache-buster, verifies each against its own
record, then compares every item id present in both on the named fields. Prints ids in both,
only in the pack, only in the chunk, and the ids whose fields disagree, with per-field counts.
Exits 1 on any disagreement, 2 when the intersection is empty (nothing was compared).

USAGE
  python3 _dev/assert_two_copies.py [--fields answer,stem,options,explanation] [--limit 20]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, time, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = base64.b64decode(open(os.environ.get('HAP_CONTENT_KEY', '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')).read().strip())
BASE = os.environ.get('HAP_ORIGIN', 'https://mtarekm.github.io/hematologyacademy/')
ap = argparse.ArgumentParser()
ap.add_argument('--fields', default='answer,stem,options,explanation,distractors,ask,objective,topic,tag,source,source_book,source_url,page,pdf_page,ak,n,sec,step,chapter')
ap.add_argument('--limit', type=int, default=10)
a = ap.parse_args()
fields = a.fields.split(',')
cb = '?cb=%d' % int(time.time())

def get(p):
    with urllib.request.urlopen(BASE + p + cb, timeout=30) as r:
        return r.read()

ver = json.loads(get('version.json'))
print('origin build %s' % ver.get('build'))
meta = json.loads(get('meta.json'))
part = [f for f in meta['files'] if f['k'] == 'c:ug-items']
if not part:
    print('VERDICT: NO RESULT - no c:ug-items part served'); sys.exit(2)
part = part[0]
raw = get(part['n'])
if hashlib.sha256(raw).hexdigest() != part['h']:
    print('VERDICT: FAIL - served pack does not hash to its meta record'); sys.exit(1)
plain = AESGCM(KEY).decrypt(base64.b64decode(part['iv']), raw, None)
if plain[:2] == b'\x1f\x8b':
    plain = gzip.decompress(plain)
pack = json.loads(plain)
html = get('index.html').decode()
m = re.search(r's2data-[a-f0-9]+\.js', html)
if not m:
    print('VERDICT: NO RESULT - served index.html names no s2data chunk'); sys.exit(2)
chunk_name = m.group(0)
chunk_text = get(chunk_name).decode()
chunk = json.loads(chunk_text[len('window.__S2DATA='):])
print('pack c:ug-items %s: %d items, %d B' % (part['n'], len(pack), part['sz']))
print('chunk %s: %d items, %d B' % (chunk_name, len(chunk), len(chunk_text.encode())))
pk = {str(i.get('id')): i for i in pack if isinstance(i, dict) and 'id' in i}
ck = {str(i.get('id')): i for i in chunk if isinstance(i, dict) and 'id' in i}
both = sorted(set(pk) & set(ck))
print('ids in both %d | pack only %d | chunk only %d' % (len(both), len(set(pk) - set(ck)), len(set(ck) - set(pk))))
if not both:
    print('VERDICT: NO RESULT - the two copies share no item id, so nothing was compared'); sys.exit(2)
diff = {}; per_field = {}
for i in both:
    for f in fields:
        if pk[i].get(f) != ck[i].get(f):
            diff.setdefault(i, []).append(f); per_field[f] = per_field.get(f, 0) + 1
print('differences: %d in %d rows compared, %d fields each' % (len(diff), len(both), len(fields)))
if per_field:
    print('per-field counts: %s' % json.dumps(per_field, sort_keys=True))
for i in list(diff)[:a.limit]:
    print('  %s: %s' % (i, ','.join(diff[i])))
if diff:
    print('VERDICT: FAIL - %d differences in %d rows compared; the fold moved one copy and not the other' % (len(diff), len(both)))
    sys.exit(1)
print('VERDICT: PASS - both copies agree on every named field for %d shared item(s)' % len(both))
