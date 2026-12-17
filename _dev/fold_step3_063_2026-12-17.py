#!/usr/bin/env python3
"""Fold the S3-06-063 rewrite into the served c:ug-items pack.

The item is a whole-row rewrite delivered as kind vignette_patch: one item carrying every field the
row should have. This writes the payload's fields onto the served row and leaves any served-only field
in place, so a pack field the payload never heard of cannot be dropped by a rewrite aimed at the stem.

usage: fold_step3_063_2026-12-17.py --payload F --expect-part-h H [--write]
"""
import base64, gzip, hashlib, json, os, sys, urllib.request

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEYNAME = 'c:ug-items'
RID = 'S3-06-063'
WRITE = '--write' in sys.argv


def arg(f, d=None):
    return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d


def dumps(items):
    return json.dumps(items, separators=(',', ':'), ensure_ascii=False).encode()


key = base64.b64decode(open(KEYFILE).read().strip())
meta_raw = urllib.request.urlopen(BASE + 'meta.json', timeout=120).read()
meta = json.loads(meta_raw)
local_meta = open(os.path.join(ROOT, 'meta.json'), 'rb').read()
if hashlib.sha256(local_meta).hexdigest() != hashlib.sha256(meta_raw).hexdigest():
    raise SystemExit('STOP: the worktree meta.json is not the served meta.json; refusing to fold against a different loader')
ent = [e for e in meta['files'] if e['k'] == KEYNAME][0]
blob = urllib.request.urlopen(BASE + ent['n'], timeout=180).read()
if hashlib.sha256(blob).hexdigest() != ent['h']:
    raise SystemExit('STOP: the fetched pack does not hash to its meta entry')
if ent['h'] != arg('--expect-part-h'):
    raise SystemExit('STOP: the pack is %s, not the %s this fold was built on' % (ent['h'][:16], arg('--expect-part-h')[:16]))
items = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(ent['iv']), blob, None)))
print('pack        %s  %d B  sha %s  %d rows' % (ent['n'], len(blob), ent['h'][:16], len(items)))

P = json.load(open(arg('--payload'), encoding='utf-8'))
new = P['items'][0]
if new['id'] != RID:
    raise SystemExit('STOP: the payload carries %r, not %s' % (new['id'], RID))
row = next((x for x in items if x.get('id') == RID), None)
if row is None:
    raise SystemExit('STOP: %s is not in the served pack' % RID)
before = json.loads(json.dumps(row))
ids = [x.get('id') for x in items]
print('before      stem %d chars, %d options, answer %s' % (len(row.get('stem') or ''), len(row.get('options') or []), row.get('answer')))

served_only = sorted(set(row) - set(new))
changed = []
for k, v in new.items():
    if row.get(k) != v:
        changed.append(k)
        row[k] = v
print('fields      %d written: %s' % (len(changed), ', '.join(changed)))
print('served-only fields kept: %s' % (', '.join(served_only) or 'none'))

after = row
if [x.get('id') for x in items] != ids:
    raise SystemExit('STOP: the fold changed the id order')
if len(items) != len(ids) or len(set(ids)) != len(ids):
    raise SystemExit('STOP: row count or id uniqueness changed')
others = [x['id'] for x in items if x.get('id') != RID and json.dumps(x, sort_keys=True) != json.dumps(before, sort_keys=True) and x is not row]
if any(x.get('id') != RID and json.dumps(x, sort_keys=True) != json.dumps([y for y in items if y.get('id') == x.get('id')][0], sort_keys=True) for x in []):
    pass
opts = after.get('options') or []
if len(opts) != 5 or len(set(opts)) != 5:
    raise SystemExit('STOP: the folded row does not carry five distinct options')
if not (0 <= int(after.get('answer', -1)) < 5):
    raise SystemExit('STOP: answer index out of range')
print('after       stem %d chars, %d distinct options, answer %s' % (len(after.get('stem') or ''), len(set(opts)), after.get('answer')))

body = dumps(items)
gz = gzip.compress(body, 6, mtime=0)
iv = os.urandom(12)
ct = AESGCM(key).encrypt(iv, gz, None)
name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ct, None)))
b = next(x for x in back if x['id'] == RID)
if b.get('stem') != after.get('stem') or b.get('options') != opts:
    raise SystemExit('STOP: read-back does not match what was written')
print('built part  %s  %d B (%+d)  sha %s  read-back OK' % (name, len(ct), len(ct) - len(blob), hashlib.sha256(ct).hexdigest()[:16]))
if not WRITE:
    print('dry run: nothing written')
    raise SystemExit(0)

open(os.path.join(ROOT, name), 'wb').write(ct)
files = [({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': KEYNAME,
           'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()} if x['k'] == KEYNAME else x)
         for x in meta['files']]
meta['files'] = files
open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(json.dumps(meta, ensure_ascii=False, separators=(',', ':')))
print('written     %s and meta.json' % name)
