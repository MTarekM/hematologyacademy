#!/usr/bin/env python3
"""Replace one served lecture print with a newly rendered one, same dl: key, new part.

usage: replace_print_2026-12-17.py --key K --pdf F [--write]

The dl: key is the record's name (dl:md-<key>.pdf); only the part behind it moves. The old part stays in the
tree untouched: it is the rollback for this replacement, and a content-addressed name is never rewritten.
Every guard the lecture publisher carries that applies here applies here too - the PDF must be a PDF, the key
must already exist in the meta rows, and the new part must be written before meta.json names it.
"""
import base64, hashlib, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
WRITE = '--write' in sys.argv
def arg(f, d=None): return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d

KEY, PDF = arg('--key'), arg('--pdf')
key = base64.b64decode(open(KEYFILE).read().strip())
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
files = meta['files']

raw = open(PDF, 'rb').read()
if not raw.startswith(b'%PDF-'):
    raise SystemExit('STOP: not a PDF')
dlk = 'dl:md-%s.pdf' % KEY
rows = [f for f in files if f['k'] == dlk]
if len(rows) != 1:
    raise SystemExit('STOP: %d meta rows named %s' % (len(rows), dlk))
old = rows[0]
iv = os.urandom(12)
ct = AESGCM(key).encrypt(iv, raw, None)
name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
new = {'k': dlk, 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()[:20]}
print('print    %d B sha256 %s' % (len(raw), hashlib.sha256(raw).hexdigest()[:16]))
print('old part %s %d B h %s' % (old['n'], old['sz'], old['h']))
print('new part %s %d B h %s' % (name, len(ct), new['h']))
if any(f['n'] == name for f in files):
    raise SystemExit('STOP: that part name is already in the tree')
files2 = [new if f is old else f for f in files]
if len(files2) != len(files):
    raise SystemExit('STOP: row count changed')
print('meta     %d rows, %d dl: (unchanged count)' % (len(files2), sum(1 for f in files2 if str(f['k']).startswith('dl:'))))
if not WRITE:
    print('DRY RUN'); raise SystemExit(0)
open(os.path.join(ROOT, name), 'wb').write(ct)
meta2 = dict(meta); meta2['files'] = files2
json.dump(meta2, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
back = json.load(open(os.path.join(ROOT, 'meta.json')))
if back['files'] != files2:
    raise SystemExit('STOP: meta.json on disk is not the one written')
print('wrote    %s, meta.json %d rows' % (name, len(files2)))
