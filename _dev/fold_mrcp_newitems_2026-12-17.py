#!/usr/bin/env python3
"""fold_mrcp_newitems_2026-12-17: append declared-new MRCP items to the served c:mrcp-items pack.

Guards, each a hard stop:
  1 the served pack's ciphertext sha256 and plaintext sha256 equal the ones the payload names
  2 the served plaintext re-serialises byte for byte
  3 every new id is absent from the served pack, and the payload declares exactly those ids
  4 removing the appended rows reproduces the served plaintext byte for byte
  5 the built part decrypts back to the edited plaintext and hashes to its own name
  6 the row count moves by exactly the number of new ids, and the part split is reported

usage: fold_mrcp_newitems_2026-12-17.py --payload F [--write]
"""
import argparse, base64, gzip, hashlib, json, os, shutil, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
enc = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()
sha = lambda b: hashlib.sha256(b).hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument('--payload', action='append', required=True)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

key = base64.b64decode(open(KEYFILE).read().strip())
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
f = [x for x in meta['files'] if x['k'] == 'c:mrcp-items']
if len(f) != 1:
    raise SystemExit('STOP: meta.json carries %d c:mrcp-items rows' % len(f))
f = f[0]
raw = open(os.path.join(ROOT, f['n']), 'rb').read()
plain = AESGCM(key).decrypt(base64.b64decode(f['iv']), raw, None)
served_raw = gzip.decompress(plain)

PAYLOADS = [json.load(open(x)) for x in a.payload]
bases = {(P['base_pack_sha256'], P['base_served_plaintext_sha256']) for P in PAYLOADS}
if len(bases) != 1:
    raise SystemExit('STOP: the payloads name %d different bases; one cut must be built on one base' % len(bases))
P = PAYLOADS[0]
new_ids = [str(i) for x in PAYLOADS for i in x['new_ids']]
items = [it for x in PAYLOADS for it in x['items']]
if sha(raw) != P['base_pack_sha256']:
    raise SystemExit('STOP: served pack ciphertext sha %s is not the %s the payload names' % (sha(raw)[:16], P['base_pack_sha256'][:16]))
if sha(served_raw) != P['base_served_plaintext_sha256']:
    raise SystemExit('STOP: served plaintext sha %s is not the %s the payload names' % (sha(served_raw)[:16], P['base_served_plaintext_sha256'][:16]))
print('GATE 1  served pack %s, %d B ciphertext, %d B plaintext, both hashes equal the payload header: PASS'
      % (f['n'], len(raw), len(served_raw)))
D = json.loads(served_raw)
if enc(D) != served_raw:
    raise SystemExit('STOP: the served plaintext does not re-serialise byte for byte')
print('GATE 2  the served plaintext re-serialises byte for byte: PASS')

ids = {str(x.get('id')) for x in D}
if [str(x['id']) for x in items] != new_ids:
    raise SystemExit('STOP: the payload items do not carry exactly its declared new ids')
present = [i for i in new_ids if i in ids]
if present:
    raise SystemExit('STOP: %d of the new ids are already in the served pack: %s' % (len(present), present[:4]))
print('GATE 3  %d of %d new ids absent from the served pack, %d rows there now: PASS' % (len(new_ids), len(new_ids), len(D)))

before_split = {}
for x in D:
    before_split[str(x.get('part'))] = before_split.get(str(x.get('part')), 0) + 1
edited = D + items
edited_raw = enc(edited)
# reversal
back = json.loads(edited_raw)
for _ in range(len(items)):
    back.pop()
if enc(back) != served_raw:
    raise SystemExit('STOP: removing the appended rows does not reproduce the served plaintext')
print('GATE 4  appending then removing reproduces the served plaintext byte for byte: PASS')

after_split = {}
for x in edited:
    after_split[str(x.get('part'))] = after_split.get(str(x.get('part')), 0) + 1
if len(edited) != len(D) + len(new_ids):
    raise SystemExit('STOP: row count moved by %d, expected %d' % (len(edited) - len(D), len(new_ids)))
print('GATE 6  rows %d -> %d (+%d); part split before %s after %s'
      % (len(D), len(edited), len(new_ids), before_split, after_split))

gzb = gzip.compress(edited_raw, 9, mtime=0)
iv = os.urandom(12)
ct = AESGCM(key).encrypt(iv, gzb, None)
name = sha(ct)[:16] + '.bin'
open(os.path.join('/tmp', name), 'wb').write(ct)
back2 = gzip.decompress(AESGCM(key).decrypt(iv, open(os.path.join('/tmp', name), 'rb').read(), None))
if back2 != edited_raw or sha(open(os.path.join('/tmp', name), 'rb').read())[:16] != name.split('.')[0]:
    raise SystemExit('STOP: the built part does not decrypt back to the edited plaintext or does not hash to its name')
print('GATE 5  built part %s, %d B ciphertext, %d B gzipped, decrypts back and hashes to its own name: PASS'
      % (name, len(ct), len(gzb)))
print('  old part: %s %d B' % (f['n'], f['sz']))

if not a.write:
    print('dry run: nothing written')
    sys.exit(0)
shutil.copy(os.path.join('/tmp', name), os.path.join(ROOT, name))
f['n'], f['iv'], f['sz'], f['h'] = name, base64.b64encode(iv).decode(), len(ct), sha(ct)
json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
print('written %s and meta.json' % name)
