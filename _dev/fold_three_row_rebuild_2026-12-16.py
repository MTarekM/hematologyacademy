#!/usr/bin/env python3
"""Replace three option sets wholesale, after the recut has already run on the same rows.

WHY THE BEFORE-CHECK IS NOT THE PAYLOAD'S `served` BLOCK: that block quotes the bank BEFORE the recut, and
this file runs after it, so the block is one step stale by construction. The check made instead is that the
pre-rebuild options are exactly the recut's output for that row - the served set with the recut's key at
the index the recut wrote. That is stronger than "whatever is there now" and it still refuses a run whose
predecessor did not land.

usage: fold_three_row_rebuild_2026-12-16.py --payload F --expect-sha S [--write]
"""
import argparse, base64, gzip, hashlib, json, os, shutil, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CHUNK = 4194320
enc = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()
sha = lambda b: hashlib.sha256(b).hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument('--payload', required=True)
ap.add_argument('--expect-sha', required=True)
ap.add_argument('--recut', required=True, help='the recut payload, for the key each row now carries')
ap.add_argument('--recut-sha', required=True)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

got = sha(open(a.payload, 'rb').read())
if got != a.expect_sha:
    raise SystemExit('REFUSING: payload sha256 is %s, the declared sha is %s. A fold input must hash to the '
                     'sha declared when it was sent; a path named in prose is not a file to go and fetch.'
                     % (got[:16], a.expect_sha[:16]))
gr = sha(open(a.recut, 'rb').read())
if gr != a.recut_sha:
    raise SystemExit('REFUSING: recut sha256 is %s, the declared sha is %s' % (gr[:16], a.recut_sha[:16]))
print('payload %s sha %s | recut sha %s - both match their declarations' % (a.payload.split('/')[-1], got[:16], gr[:16]))

key = base64.b64decode(open(KEYFILE).read().strip())
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
sparts = [f for f in meta['files'] if f['k'] == 's']
blob = b''
for f in sparts:
    raw = open(os.path.join(ROOT, f['n']), 'rb').read()
    if sha(raw) != f['h']:
        raise SystemExit('STOP: part %s does not match its h' % f['n'])
    blob += AESGCM(key).decrypt(base64.b64decode(f['iv']), raw, None)
served_raw = gzip.decompress(blob)
D = json.loads(served_raw)
if enc(D) != served_raw:
    raise SystemExit('STOP: the served plaintext does not re-serialise byte for byte')
print('served  %d parts, %d B plaintext, re-serialises: PASS' % (len(sparts), len(served_raw)))

def view(d):
    out = {}
    for k, v in d.items():
        if k.startswith('data/imgsba') and isinstance(v, dict):
            out[k[len('data/'):]] = v[[kk for kk in v if isinstance(v[kk], list)][0]]
    return out
packs = view(D)

recut = json.load(open(a.recut, encoding='utf-8'))
recut_by = {str(r['id']): r for r in recut['rows']}
P = json.load(open(a.payload, encoding='utf-8'))
undo = []
for r in P['rows']:
    rid = str(r['id'])
    bank = r['pack']
    hits = [(i, x) for i, x in enumerate(packs[bank]) if str(x.get('id')) == rid and str(x.get('qn')) == str(r['qn'])]
    if len(hits) != 1:
        raise SystemExit('STOP: %s/%s resolves to %d rows in %s' % (rid, r['qn'], len(hits), bank))
    i, row = hits[0]
    rc = recut_by[rid]
    idx = rc['replace_option_index']
    expected = list(r['served']['options'])
    expected[idx] = rc['proposed_key']
    if list(row['options']) != expected:
        raise SystemExit('STOP: %s pre-rebuild options are not the recut output for this row' % rid)
    undo.append(('row', bank, rid, list(row['options']), row.get('answer'), row.get('explanation')))
    row['options'] = list(r['proposed_options'])
    row['answer'] = 0
    row['explanation'] = r['proposed_explanation']
    if r.get('proposed_stem') and r['proposed_stem'] != row.get('stem'):
        raise SystemExit('STOP: %s proposes a new stem; this file says the stem is unchanged' % rid)
    lens = [len(o) for o in row['options']]
    print('  %-6s %s options -> %d, key 0 = %r (%d chars), longest other %d, delta %+d'
          % (rid, bank, len(lens), row['options'][0], lens[0], max(lens[1:]), lens[0] - max(lens[1:])))

edited_raw = enc(D)
for step in reversed(undo):
    _, bank, rid, opts, ans, expl = step
    row = [x for x in packs[bank] if str(x.get('id')) == rid][0]
    row['options'] = opts
    if ans is None:
        row.pop('answer', None)
    else:
        row['answer'] = ans
    if expl is None:
        row.pop('explanation', None)
    else:
        row['explanation'] = expl
if enc(D) != served_raw:
    raise SystemExit('STOP: reversing the rebuild does not reproduce the pre-rebuild plaintext')
print('REVERSAL  undoing the rebuild reproduces the pre-rebuild plaintext byte for byte: PASS')
D = json.loads(edited_raw)
packs2 = view(D)
named = sorted({r['pack'] for r in P['rows']})
differing = sorted(k for k in packs2 if packs2[k] != packs[k])
print('  banks named %r, differing %r' % (named, differing))
if differing != named:
    raise SystemExit('STOP: differing banks are not exactly the named banks')

gzb = gzip.compress(edited_raw, 9, mtime=0)
chunks = [gzb[i:i + CHUNK] for i in range(0, len(gzb), CHUNK)]
built = []
for i, ch in enumerate(chunks):
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, ch, None)
    built.append({'n': sha(ct)[:16] + '.bin', 'iv': base64.b64encode(iv).decode(), 'k': 's', 'sz': len(ct), 'h': sha(ct)})
print('BUILD  %d B gzipped, %d parts: %s' % (len(gzb), len(built), ', '.join(b['n'] for b in built)))
for i, b in enumerate(built):
    open(os.path.join('/tmp', b['n']), 'wb').write(AESGCM(key).encrypt(base64.b64decode(b['iv']), chunks[i], None))
back = b''.join(AESGCM(key).decrypt(base64.b64decode(b['iv']), open(os.path.join('/tmp', b['n']), 'rb').read(), None) for b in built)
if gzip.decompress(back) != edited_raw:
    raise SystemExit('STOP: built parts do not reassemble')
for b in built:
    if sha(open(os.path.join('/tmp', b['n']), 'rb').read())[:16] != b['n'].split('.')[0]:
        raise SystemExit('STOP: built part %s does not hash to its name' % b['n'])
print('GATE 7  built parts reassemble and each hashes to its own name: PASS')
if not a.write:
    print('dry run: nothing written')
    sys.exit(0)
for b in built:
    shutil.copy(os.path.join('/tmp', b['n']), os.path.join(ROOT, b['n']))
meta['files'] = [f for f in meta['files'] if f['k'] != 's'] + built
json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
print('written %d part(s) and meta.json' % len(built))
