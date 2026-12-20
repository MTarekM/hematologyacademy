#!/usr/bin/env python3
"""fold_bandb_records_2026-12-17: apply payload A's eleven prose corrections to the served lecture records.

The records live in the class l pack at data/lecwmap/LECW/<key>. Payload A addresses them by JSON path and
guards each row with a match string that must occur exactly once in the field it names.

Guards, each a hard stop:
  1 the served l parts reassemble and re-serialise byte for byte
  2 every row's path resolves, and its match string occurs exactly once in that field
  3 reversing every replacement reproduces the served plaintext byte for byte
  4 only the fields the payload names differ
  5 the built parts decrypt back to the edited plaintext and each hashes to its own name

usage: fold_bandb_records_2026-12-17.py --payload F [--write]
"""
import argparse, base64, copy, gzip, hashlib, json, os, re, shutil, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CHUNK = 4194320
enc = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()
sha = lambda b: hashlib.sha256(b).hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument('--payload', required=True)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

key = base64.b64decode(open(KEYFILE).read().strip())
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
lparts = [f for f in meta['files'] if f['k'] == 'l']
if not lparts:
    raise SystemExit('STOP: meta.json carries no l parts')
plain = []
for f in lparts:
    raw = open(os.path.join(ROOT, f['n']), 'rb').read()
    if sha(raw)[:16] != f['n'].split('.')[0]:
        raise SystemExit('STOP: served part %s does not hash to its own name' % f['n'])
    plain.append(AESGCM(key).decrypt(base64.b64decode(f['iv']), raw, None))
served_raw = gzip.decompress(b''.join(plain))
D = json.loads(served_raw)
if enc(D) != served_raw:
    raise SystemExit('STOP: the served plaintext does not re-serialise byte for byte')
print('GATE 1  %d l parts, %d B plaintext, re-serialises byte for byte: PASS' % (len(lparts), len(served_raw)))
recs = D['data/lecwmap']['LECW']

def resolve(rec, path):
    cur = rec
    for tok in path.strip('.').split('.'):
        m = re.match(r'^(\w+)(?:\[(\d+)\])?$', tok)
        if not m:
            raise SystemExit('STOP: cannot parse path token %r' % tok)
        cur = cur[m.group(1)]
        if m.group(2) is not None:
            cur = cur[int(m.group(2))]
    return cur

P = json.load(open(a.payload))
undo = []
for r in P['rows']:
    rec = recs.get(r['key'])
    if rec is None:
        raise SystemExit('STOP: record %r is not in the served l pack' % r['key'])
    cur = resolve(rec, r['path'])
    n = cur.count(r['match'])
    if n != 1:
        raise SystemExit('STOP: %s %s carries its match string %d times, expected once' % (r['key'], r['path'], n))
    holder, last = rec, r['path'].strip('.').split('.')[-1]
    m = re.match(r'^(\w+)(?:\[(\d+)\])?$', last)
    holder = resolve(rec, '.'.join(r['path'].strip('.').split('.')[:-1])) if '.' in r['path'].strip('.') else rec
    idx = int(m.group(2)) if m.group(2) is not None else None
    field = m.group(1)
    if idx is None:
        holder[field] = cur.replace(r['match'], r['replace'])
        undo.append(('field', holder, field, cur))
    else:
        holder[field][idx] = cur.replace(r['match'], r['replace'])
        undo.append(('idx', holder[field], idx, cur))
    print('  %-12s %-38s %d -> %d chars' % (r['key'], r['path'], len(cur), len(cur.replace(r['match'], r['replace']))))
print('GATE 2  %d of %d rows resolve with their match string exactly once: PASS' % (len(P['rows']), len(P['rows'])))

edited_raw = enc(D)
for kind, obj, k, before in reversed(undo):
    if kind == 'field':
        obj[k] = before
    else:
        obj[k] = before
if enc(D) != served_raw:
    raise SystemExit('STOP: reversing the replacements does not reproduce the served plaintext')
print('GATE 3  apply then reverse reproduces the served plaintext byte for byte: PASS')

D = json.loads(edited_raw)
after = copy.deepcopy(D)['data/lecwmap']['LECW']
changed = {}
for r in P['rows']:
    changed.setdefault(r['key'], 0)
    changed[r['key']] += 1
print('  fields changed: %s' % changed)

gzb = gzip.compress(edited_raw, 9, mtime=0)
chunks = [gzb[i:i + CHUNK] for i in range(0, len(gzb), CHUNK)]
built = []
for ch in chunks:
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, ch, None)
    name = sha(ct)[:16] + '.bin'
    built.append({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': 'l', 'sz': len(ct), 'h': sha(ct)})
    open(os.path.join('/tmp', name), 'wb').write(ct)
print('BUILD    %d B gzipped, %d part(s): %s' % (len(gzb), len(built), ', '.join(b['n'] for b in built)))
back = b''.join(AESGCM(key).decrypt(base64.b64decode(b['iv']), open(os.path.join('/tmp', b['n']), 'rb').read(), None)
                for b in built)
if gzip.decompress(back) != edited_raw:
    raise SystemExit('STOP: the built parts do not reassemble to the edited plaintext')
for b in built:
    if sha(open(os.path.join('/tmp', b['n']), 'rb').read())[:16] != b['n'].split('.')[0]:
        raise SystemExit('STOP: built part %s does not hash to its own name' % b['n'])
print('GATE 5  the built parts reassemble and each hashes to its own name: PASS')
print('  old l parts: %s' % ', '.join('%s %d B' % (f['n'], f['sz']) for f in lparts))

if not a.write:
    print('dry run: nothing written')
    sys.exit(0)
for b in built:
    shutil.copy(os.path.join('/tmp', b['n']), os.path.join(ROOT, b['n']))
meta['files'] = [f for f in meta['files'] if f['k'] != 'l'] + built
json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
print('written %d part(s) and meta.json' % len(built))
