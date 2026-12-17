#!/usr/bin/env python3
"""Publish one lecture into the class l pack: its print artefact, its deck, and its page entry.

usage: publish_lecture_lpack_2026-12-17.py --key K --record F --sha S --pdf F --pdf-sha S
        --pages N --deck F --deck-sha S --grp G --subg S [--write]

Why this exists: _dev/publish_lecture_2026-12-12.py writes payload['data/lectures']['LECTURES'] into the d pack,
which is where lectures lived on 12 December. They live in the class l pack now: two parts, one gzip stream across
the concatenated plaintexts, five top-level keys (data/lecfigs1, data/lectures, data/lecwmap, data/nofig,
data/qimages) and 432 records under data/lectures -> LECTURES. A publisher aimed at d would write an entry the app
merges into window.__D and nobody would see it was in the wrong part on disk.
"""
import base64, collections, gzip, hashlib, json, os, subprocess, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
WRITE = '--write' in sys.argv


def arg(f, d=None):
    return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d


KEY, GRP, SUBG = arg('--key'), arg('--grp'), arg('--subg')
REC, PDF, DECK = arg('--record'), arg('--pdf'), arg('--deck')
WANT_SHA, WANT_PDF_SHA, WANT_DECK_SHA = arg('--sha'), arg('--pdf-sha'), arg('--deck-sha')
WANT_PAGES = int(arg('--pages', '0'))

key = base64.b64decode(open(KEYFILE).read().strip())
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
files = meta['files']

raw = open(REC, 'rb').read()
got = hashlib.sha256(raw).hexdigest()
print('record   %d B sha %s' % (len(raw), got[:16]))
if got != WANT_SHA:
    raise SystemExit('STOP: record sha %s is not the one given' % got[:16])
rec = json.loads(raw)
if isinstance(rec, list):
    rec = rec[0]
if rec.get('key') != KEY:
    raise SystemExit('STOP: record declares key %r' % rec.get('key'))

pdf = open(PDF, 'rb').read()
if not pdf.startswith(b'%PDF-'):
    raise SystemExit('STOP: print is not a PDF')
pg = int(subprocess.run(['pdfinfo', PDF], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0])
if hashlib.sha256(pdf).hexdigest() != WANT_PDF_SHA or (WANT_PAGES and pg != WANT_PAGES):
    raise SystemExit('STOP: print sha/pages do not match')
print('print    %d B sha ok, %d pages (row says %d)' % (len(pdf), pg, WANT_PAGES))

deck = open(DECK, 'rb').read()
if hashlib.sha256(deck).hexdigest() != WANT_DECK_SHA:
    raise SystemExit('STOP: deck sha does not match')
print('deck     %d B sha ok' % len(deck))

DLP = 'dl:md-%s.pdf' % KEY
DLX = 'dl:md-%s.pptx' % KEY
for k in (DLP, DLX):
    if any(f['k'] == k for f in files):
        raise SystemExit('STOP: %s already published' % k)

lrows = [f for f in files if f['k'] == 'l']
plain = b''.join(AESGCM(key).decrypt(base64.b64decode(f['iv']), open(os.path.join(ROOT, f['n']), 'rb').read(), None) for f in lrows)
payload = json.loads(gzip.decompress(plain))
if sorted(payload) != sorted(['data/lecfigs1', 'data/lectures', 'data/lecwmap', 'data/nofig', 'data/qimages']):
    raise SystemExit('STOP: the l pack has unexpected top-level keys %r' % sorted(payload))
L = payload['data/lectures']['LECTURES']
print('lectures %d, keys %r' % (len(L), sorted(payload)))
if any(x.get('key') == KEY for x in L):
    raise SystemExit('STOP: %s is already in the payload' % KEY)

entry = dict(rec)
entry['grp'], entry['subg'] = GRP, SUBG
out = list(L) + [entry]
before = collections.Counter((x.get('grp'), x.get('subg')) for x in L)
after = collections.Counter((x.get('grp'), x.get('subg')) for x in out)
moved = {k: after[k] - before.get(k, 0) for k in after if after[k] != before.get(k, 0)}
print('lectures %d -> %d, movement %r' % (len(L), len(out), moved))
if moved != {(GRP, SUBG): 1}:
    raise SystemExit('STOP: movement is %r' % (moved,))

p2 = dict(payload)
p2['data/lectures'] = dict(payload['data/lectures'])
p2['data/lectures']['LECTURES'] = out
changed = [k for k in payload if json.dumps(p2[k], sort_keys=True) != json.dumps(payload[k], sort_keys=True)]
if changed != ['data/lectures']:
    raise SystemExit('STOP: more than data/lectures would change: %r' % changed)
back = dict(p2)
back['data/lectures'] = dict(payload['data/lectures'])
back['data/lectures']['LECTURES'] = L
if json.dumps(back, ensure_ascii=False, sort_keys=True) != json.dumps(payload, ensure_ascii=False, sort_keys=True):
    raise SystemExit('STOP: removing the entry again does not reproduce the served payload')
print('guard    removing the entry reproduces the served payload exactly')

body = json.dumps(p2, ensure_ascii=False, separators=(',', ':')).encode()
gz = gzip.compress(body, 9)
cap = lrows[0]['sz'] - 16
chunks = [gz[i:i + cap] for i in range(0, len(gz), cap)]
new_rows, new_bins = [], []
for p in chunks:
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, p, None)
    n = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
    new_rows.append({'k': 'l', 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                     'h': hashlib.sha256(ct).hexdigest()})
    new_bins.append((n, ct))
print('l pack   %d B gzip -> %d parts %s' % (len(gz), len(chunks), [r['n'] for r in new_rows]))

dl_rows, dl_bins = [], []
for k, blob in ((DLP, pdf), (DLX, deck)):
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, blob, None)
    n = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
    dl_rows.append({'k': k, 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                    'h': hashlib.sha256(ct).hexdigest()[:20]})
    dl_bins.append((n, ct))
    print('artefact %s -> %s (%d B ciphertext)' % (k, n, len(ct)))

files2 = [f for f in files if f['k'] != 'l'] + new_rows + dl_rows
print('meta     %d rows -> %d (dl: %d -> %d)' % (len(files),
      len(files2), sum(1 for f in files if str(f['k']).startswith('dl:')),
      sum(1 for f in files2 if str(f['k']).startswith('dl:'))))
missing = [f['n'] for f in files2 if not os.path.exists(os.path.join(ROOT, f['n'])) and f['n'] not in [b[0] for b in new_bins + dl_bins]]
if missing:
    raise SystemExit('STOP: meta would name files not in the tree: %s' % missing[:5])
print('guard    every part meta names is in the tree or being written now')

if not WRITE:
    print('DRY RUN')
    raise SystemExit(0)

for n, ct in new_bins + dl_bins:
    open(os.path.join(ROOT, n), 'wb').write(ct)
meta2 = dict(meta)
meta2['files'] = files2
json.dump(meta2, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
back_meta = json.load(open(os.path.join(ROOT, 'meta.json')))
if back_meta['files'] != files2:
    raise SystemExit('STOP: meta.json on disk is not the one written')
print('wrote    %d new parts, meta.json %d rows' % (len(new_bins) + len(dl_bins), len(files2)))
