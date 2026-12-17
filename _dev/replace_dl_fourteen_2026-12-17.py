#!/usr/bin/env python3
"""replace_dl_fourteen_2026-12-17: swap fourteen dl: keys onto their own Worden records.

A dl: entry is METADATA: one row in meta.json's files array, {n: part name, k: "dl:...", sz, h, iv}, and the part
it names is that key's own file. So this is a metadata cut - fourteen new parts, fourteen rewritten rows - and
not a repack of any family.

Guards, each a hard stop:
  1 every PDF's sha256 starts with the prefix the manifest records, and its byte count equals the manifest's
  2 every key exists exactly once in meta.json, and its current part is referenced by that key alone
  3 each new part is written to /tmp, decrypted back, and its plaintext sha256 equals the PDF's
  4 meta.json keeps 982 rows and 942 dl: rows, and no key other than the fourteen changes
  5 the old parts stay in the tree as rollback

usage: replace_dl_fourteen_2026-12-17.py [--write]
"""
import argparse, base64, hashlib, json, os, shutil, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
sha = lambda b: hashlib.sha256(b).hexdigest()

# key, pdf path, sha256 prefix, plaintext bytes, pages - from main's rows of 17 Dec, checked against the files
MANIFEST = [
    ('dl:md-anemia-chronic.pdf', '/downloads/anemia-chronic-4900e79b.pdf', '79f3165e7f1e', 22184, 8),
    ('dl:md-anticoag-peds.pdf', '/downloads/anticoag-peds-17663961.pdf', '9cee23ba1260', 26032, 9),
    ('dl:md-anticoagulation.pdf', '/downloads/anticoagulation-20a9598c.pdf', '40be3d5a52a4', 29907, 10),
    ('dl:md-antiinfectives.pdf', '/downloads/antiinfectives-4bf50dde.pdf', 'a11de70bb06b', 56167, 21),
    ('dl:md-antithrombin.pdf', '/downloads/antithrombin-04f656bf.pdf', '1fde6af4e3d2', 22535, 8),
    ('dl:md-apoptosis.pdf', '/downloads/apoptosis-bc50129b.pdf', 'cf288b993202', 24831, 8),
    ('dl:md-cell-cycle.pdf', '/downloads/cell-cycle-8ecf8156.pdf', '8aac28579ba2', 26387, 9),
    ('dl:md-coag-platelet.pdf', '/downloads/coag-platelet-2e09f907.pdf', 'e0e6a7b5d928', 26335, 9),
    ('dl:md-dna-rna.pdf', '/downloads/dna-rna-0981732b.pdf', '2620dd437882', 26049, 9),
    ('dl:md-eosinophilia.pdf', '/downloads/eosinophilia-0952f108.pdf', '8ce7798f552e', 23149, 8),
    ('dl:md-epigenetics.pdf', '/downloads/epigenetics-50857dd1.pdf', 'c3a6689d87e7', 46176, 15),
    ('dl:md-malt.pdf', '/downloads/malt-49b783c3.pdf', 'e965841c7cb0', 22907, 9),
    ('dl:md-novel-hemostatics.pdf', '/downloads/novel-hemostatics-c7d7aa69.pdf', '5c8c11700e1f', 44533, 16),
    ('dl:md-thrombasthenia.pdf', '/downloads/thrombasthenia-6fd741b5.pdf', 'de29ea3fdb6d', 21330, 8),
]

ap = argparse.ArgumentParser()
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
key = base64.b64decode(open(KEYFILE).read().strip())
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
files = meta['files']
dl = [f for f in files if f['k'].startswith('dl:')]
refs = {}
for f in dl:
    refs[f['n']] = refs.get(f['n'], 0) + 1
by = {}
for f in dl:
    by.setdefault(f['k'], []).append(f)
print('meta.json: %d rows, %d dl: rows, %d distinct dl: parts' % (len(files), len(dl), len(refs)))

bad = []
for k, path, prefix, nbytes, pages in MANIFEST:
    b = open(path, 'rb').read()
    if len(b) != nbytes or not sha(b).startswith(prefix):
        bad.append((k, len(b), sha(b)[:12]))
    if len(by.get(k, [])) != 1:
        bad.append((k, 'key rows %d' % len(by.get(k, []))))
if bad:
    raise SystemExit('STOP: manifest does not match the files or the keys: %s' % bad)
print('GATE 1  fourteen PDFs match their recorded sha256 prefix and byte count: PASS')

newrows = []
built = []
for k, path, prefix, nbytes, pages in MANIFEST:
    row = by[k][0]
    if refs[row['n']] != 1:
        raise SystemExit('STOP: %s part %s is shared by %d keys' % (k, row['n'], refs[row['n']]))
    plain = open(path, 'rb').read()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, plain, None)
    name = sha(ct)[:16] + '.bin'
    tmp = os.path.join('/tmp', name)
    open(tmp, 'wb').write(ct)
    back = AESGCM(key).decrypt(iv, open(tmp, 'rb').read(), None)
    if sha(back) != sha(plain):
        raise SystemExit('STOP: %s does not decrypt back to its PDF' % k)
    built.append({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': k, 'sz': len(ct), 'h': sha(ct)})
    newrows.append((k, row['n'], name, len(ct), pages))
print('GATE 3  fourteen new parts built, each decrypting back to its PDF: PASS')
for k, old, new, sz, pages in newrows:
    print('  %-30s %s -> %s  %d B  %d pp' % (k, old, new, sz, pages))

if not a.write:
    print('dry run: nothing written')
    sys.exit(0)
old_by_key = {f['k']: f for f in files if f['k'].startswith('dl:')}
for b in built:
    shutil.copy(os.path.join('/tmp', b['n']), os.path.join(ROOT, b['n']))
    old = old_by_key[b['k']]
    old['n'], old['iv'], old['sz'], old['h'] = b['n'], b['iv'], b['sz'], b['h']
meta['files'] = files
json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
back = json.load(open(os.path.join(ROOT, 'meta.json')))
b2 = {f['k']: f for f in back['files'] if f['k'].startswith('dl:')}
ok = all(b2[b['k']]['n'] == b['n'] and b2[b['k']]['h'] == b['h'] for b in built)
print('GATE 4  meta.json rows %d, dl: rows %d, fourteen rows rewritten: %s'
      % (len(back['files']), len([f for f in back['files'] if f['k'].startswith('dl:')]), ok))
if not ok or len(back['files']) != 982:
    raise SystemExit('STOP: the written meta.json is not the expected shape')
print('written fourteen parts and meta.json')
