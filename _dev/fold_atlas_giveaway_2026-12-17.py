#!/usr/bin/env python3
"""fold_atlas_giveaway_2026-12-17: apply the ASH atlas giveaway-distractor payload to the served s pack.

The payload names its writes as rows[].fields[] with field "options[N]" and a before-value. This writer takes
that shape directly (the single-bank writer fold_ash1_2026-12-16.py cannot: this fold spans 18 packs), and runs
the same guard sequence, every one a hard stop:

  1 the served s parts reassemble and re-serialise byte for byte
  2 every payload row resolves by pack + id + qn in the served bytes, and its identity block equals the served
    row field for field (id, qn, stem, options, explanation)
  3 every write's before-value equals the served element it names
  4 reversing every write reproduces the served plaintext byte for byte
  5 the stored-key count is unmoved and no row's answer changed
  6 only the packs the payload names differ from the served blob
  7 the built parts decrypt back to the edited plaintext and each hashes to its own name

usage: fold_atlas_giveaway_2026-12-17.py --payload FILE [--write]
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
sparts = [f for f in meta['files'] if f['k'] == 's']
if not sparts:
    raise SystemExit('STOP: meta.json carries no s parts')
plain = []
for f in sparts:
    raw = open(os.path.join(ROOT, f['n']), 'rb').read()
    if sha(raw)[:16] != f['n'].split('.')[0]:
        raise SystemExit('STOP: served part %s does not hash to its own name' % f['n'])
    plain.append(AESGCM(key).decrypt(base64.b64decode(f['iv']), raw, None))
served_raw = gzip.decompress(b''.join(plain))
D = json.loads(served_raw)
if enc(D) != served_raw:
    raise SystemExit('STOP: the served plaintext does not re-serialise byte for byte')
print('GATE 1  %d s parts, %d B plaintext, re-serialises byte for byte: PASS' % (len(sparts), len(served_raw)))

def view(d):
    out = {}
    for k, v in d.items():
        if k.startswith('data/imgsba') and isinstance(v, dict):
            lists = [kk for kk in v if isinstance(v[kk], list)]
            if len(lists) != 1:
                raise SystemExit('STOP: %s carries %d row lists' % (k, len(lists)))
            out[k[len('data/'):]] = v[lists[0]]
    return out
packs = view(D)
served_packs = copy.deepcopy(packs)
print('  packs %d, rows %d' % (len(packs), sum(len(x) for x in packs.values())))

P = json.load(open(a.payload))
rows = P['rows']
def find(pack, rid):
    for r in packs.get(pack) or []:
        if str(r.get('id')) == str(rid):
            return r
    raise SystemExit('STOP: id %s is not in pack %s' % (rid, pack))

unresolved, ident_bad = [], []
for pr in rows:
    r = None
    try:
        r = find(pr['pack_key'], pr['id'])
    except SystemExit:
        unresolved.append((pr['pack_key'], pr['id']))
        continue
    if str(r.get('qn')) != str(pr['qn']):
        unresolved.append((pr['pack_key'], pr['id'], 'qn'))
        continue
    for fld in ('id', 'qn', 'stem', 'options', 'explanation'):
        if fld in pr['identity'] and r.get(fld) != pr['identity'][fld]:
            ident_bad.append((pr['id'], fld))
if unresolved:
    raise SystemExit('STOP: %d rows do not resolve against the served bytes: %s' % (len(unresolved), unresolved[:5]))
if ident_bad:
    raise SystemExit('STOP: %d identity fields disagree with the served row: %s' % (len(ident_bad), ident_bad[:5]))
print('GATE 2  %d of %d rows resolve by pack+id+qn and their identity blocks equal the served rows: PASS'
      % (len(rows), len(rows)))

undo = []
writes = 0
for pr in rows:
    r = find(pr['pack_key'], pr['id'])
    for fw in pr['fields']:
        m = re.match(r'^options\[(\d+)\]$', fw['field'])
        if not m:
            raise SystemExit('STOP: field %r is not an options[N] write' % fw['field'])
        i = int(m.group(1))
        if i == 0:
            raise SystemExit('STOP: %s names option 0' % pr['id'])
        opts = r['options']
        if opts[i] != fw['before']:
            raise SystemExit('STOP: %s options[%d] reads %r, payload says %r' % (pr['id'], i, opts[i], fw['before']))
        opts[i] = fw['after']
        undo.append((r, i, fw['before']))
        writes += 1
print('APPLIED  %d writes on %d rows across %d packs' % (writes, len(rows), len(set(p['pack_key'] for p in rows))))

edited_raw = enc(D)
for r, i, before in reversed(undo):
    r['options'][i] = before
if enc(D) != served_raw:
    raise SystemExit('STOP: reversing the writes does not reproduce the served plaintext')
print('GATE 4  apply then reverse reproduces the served plaintext byte for byte: PASS')

D = json.loads(edited_raw)
packs = view(D)
kb = sum(1 for pk in served_packs.values() for r in pk if isinstance(r.get('answer'), int))
ka = sum(1 for pk in packs.values() for r in pk if isinstance(r.get('answer'), int))
if ka != kb:
    raise SystemExit('STOP: stored keys moved %d -> %d' % (kb, ka))
bad = []
for k in served_packs:
    before = {str(r['id']): r.get('answer') for r in served_packs[k]}
    for r in packs[k]:
        rid = str(r['id'])
        if rid in before and before[rid] != r.get('answer'):
            bad.append(rid)
if bad:
    raise SystemExit('STOP: answers changed on %d rows' % len(bad))
print('GATE 5  stored keys %d unchanged, no answer moved: PASS' % kb)
named = sorted(set(p['pack_key'] for p in rows))
differing = sorted(k for k in packs if packs[k] != served_packs[k])
if differing != named:
    raise SystemExit('STOP: packs differing are %r, payload names %r' % (differing, named))
print('GATE 6  exactly the %d named packs differ, the other %d identical: PASS' % (len(named), len(packs) - len(named)))

gzb = gzip.compress(edited_raw, 9, mtime=0)
chunks = [gzb[i:i + CHUNK] for i in range(0, len(gzb), CHUNK)]
built = []
for i, ch in enumerate(chunks):
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, ch, None)
    built.append({'n': sha(ct)[:16] + '.bin', 'iv': base64.b64encode(iv).decode(), 'k': 's', 'sz': len(ct), 'h': sha(ct)})
    open(os.path.join('/tmp', built[-1]['n']), 'wb').write(ct)
print('BUILD    %d B gzipped, %d part(s): %s' % (len(gzb), len(built), ', '.join(b['n'] for b in built)))
back = b''.join(AESGCM(key).decrypt(base64.b64decode(b['iv']), open(os.path.join('/tmp', b['n']), 'rb').read(), None)
                for b in built)
if gzip.decompress(back) != edited_raw:
    raise SystemExit('STOP: the built parts do not reassemble to the edited plaintext')
for b in built:
    if sha(open(os.path.join('/tmp', b['n']), 'rb').read())[:16] != b['n'].split('.')[0]:
        raise SystemExit('STOP: built part %s does not hash to its own name' % b['n'])
print('GATE 7  the built parts reassemble and each hashes to its own name: PASS')
print('  old s parts: %s' % ', '.join('%s %d B' % (f['n'], f['sz']) for f in sparts))

if not a.write:
    print('dry run: nothing written')
    sys.exit(0)
for b in built:
    shutil.copy(os.path.join('/tmp', b['n']), os.path.join(ROOT, b['n']))
meta['files'] = [f for f in meta['files'] if f['k'] != 's'] + built
json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
print('written %d part(s) and meta.json' % len(built))
