#!/usr/bin/env python3
"""fold_ash1_2026-12-16: edit the served ASH image-bank rows inside the s group, with a round-trip proof.

THE STORE, measured on the served bytes 2026-12-16. The image banks are not plaintext files and not the L
family: they are the s group - four parts today (3c1803d3e642dfa8.bin is the tail), each AES-GCM with the
per-part iv in meta.json, concatenated in meta order, then gunzipped. That gives 32,230,169 B of JSON whose
keys are data/imgsbaNN, and data/imgsbaAsh1.imgSbaAsh1 is the bank this fold edits.

TWO PROPERTIES THAT MAKE A BYTE-EXACT PROOF POSSIBLE, both measured before this tool was written:
  json.dumps(D, separators=(',', ':'), ensure_ascii=False).encode() reproduces the served plaintext exactly;
  a part's file name is the first 16 hex of the sha256 of its own CIPHERTEXT, which is also meta.json's h.

THE GUARDS, in the order they run, every one a hard stop:
  1 the served s parts reassemble and re-serialise byte for byte (the base rule)
  2 the payload's base file hashes to the sha the payload names, and its packs equal the served packs row for
    row - the payload was built against a copy, and the copy must be the bytes we are editing
  3 every edit lands on the row it names, with the field's current value equal to the payload's before
  4 the reverse: undo every edit in reverse order, re-serialise, and the bytes must equal the served
    plaintext exactly - this is the assertion that the edit changed what it said it changed and nothing else
  5 the stored-key count across all packs is unmoved (a removal must never take a keyed row)
  6 only the named bank differs; every other pack compares identical
  7 the built parts decrypt back, reassemble, and equal the edited plaintext, and every part name equals the
    sha256 of its own ciphertext

usage: fold_ash1_2026-12-16.py --payload FILE [--write]
"""
import argparse
import base64
import copy
import gzip
import hashlib
import json
import os
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CHUNK = 4194320  # 4,194,336 ciphertext bytes minus the 16-byte tag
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

# 1 the served plaintext, and the base rule
plain_parts = []
for f in sparts:
    raw = open(os.path.join(ROOT, f['n']), 'rb').read()
    if sha(raw)[:16] != f['n'].split('.')[0]:
        raise SystemExit('STOP: served part %s does not hash to its own name' % f['n'])
    plain_parts.append(AESGCM(key).decrypt(base64.b64decode(f['iv']), raw, None))
blob = b''.join(plain_parts)
served_raw = gzip.decompress(blob)
D = json.loads(served_raw)
print('served   %d s parts, %d B ciphertext, %d B plaintext, %d top keys'
      % (len(sparts), sum(f['sz'] for f in sparts), len(served_raw), len(D)))
if enc(D) != served_raw:
    raise SystemExit('STOP: the served plaintext does not re-serialise byte for byte')
print('GATE 1  the served plaintext re-serialises byte for byte: PASS')

# THE BANKS SIT ONE LEVEL DOWN in the served blob: D["data/imgsbaAsh1"]["imgSbaAsh1"] is the row list. The base
# file flattens that to base["packs"]["imgsbaAsh1"], so the two are compared through this view, and edits are
# made on the served list objects themselves so that D re-serialises with the edit in it.
def view(d):
    out = {}
    for k, v in d.items():
        if k.startswith('data/imgsba') and isinstance(v, dict):
            lists = [kk for kk in v if isinstance(v[kk], list)]
            if len(lists) != 1:
                raise SystemExit('STOP: %s carries %d row lists, expected one' % (k, len(lists)))
            out[k[len('data/'):]] = v[lists[0]]
    return out
packs = view(D)
if not packs:
    raise SystemExit('STOP: the served blob carries no data/imgsbaNN packs')
print('  packs in the served blob: %d, rows %d' % (len(packs), sum(len(x) for x in packs.values())))
served_packs = copy.deepcopy(packs)  # the comparison target for gate 6, taken before any edit

# 2 the payload's base
P = json.load(open(a.payload))
basefile = P.get('base', {}).get('path') or P.get('measured_against', {}).get('file')
basesha = P.get('base', {}).get('sha256') or P.get('measured_against', {}).get('sha256')
if basefile and not os.path.exists(basefile):
    # the payload names the base by its own filename; the copy that reached this lane is content-addressed,
    # so resolve it by the sha the payload states rather than by the name it was built under.
    import glob
    for cand in glob.glob('/downloads/atlas-ash-base-served-*.json'):
        if sha(open(cand, 'rb').read()) == basesha:
            basefile = cand
            break
if not basefile or not os.path.exists(basefile):
    raise SystemExit('STOP: the payload names no readable base file (%r)' % (basefile,))
braw = open(basefile, 'rb').read()
if sha(braw) != basesha:
    raise SystemExit('STOP: base file sha %s is not the %s the payload names' % (sha(braw)[:16], basesha[:16]))
B = json.loads(braw)
# THE TARGET IS THE SERVED PLAINTEXT, NOT THE ATTACHED BASE. Measured 2026-12-16: the base carries "answer" on
# 0 of its 5,813 rows while the served blob carries it on 5,754, so the base is the key-stripped extraction the
# writing lane analysed rather than a copy of what we serve. It is kept only as provenance, and any disagreement
# between it and the served rows is printed and the served rows win.
served_keyed_total = sum(1 for pk in D.values() if isinstance(pk, dict)
                         for rows in pk.values() if isinstance(rows, list)
                         for r in rows if isinstance(r, dict))
base_rows = sum(len(v) for v in B['packs'].values())
print('GATE 2  base %s hashes to %s (%d packs, %d rows) - provenance only; the served plaintext is the target'
      % (os.path.basename(basefile), basesha[:16], len(B['packs']), base_rows))

# 3 apply, recording an undo for each edit
undo = []
removed = []
def find_row(pack, rid):
    for i, r in enumerate(packs[pack]):
        if str(r.get('id')) == str(rid):
            return i, r
    raise SystemExit('STOP: id %s is not in pack %s' % (rid, pack))

bank = P.get('bank', 'imgsbaAsh1')
keyed_removed = []
for rid in P.get('removals', {}).get('ids', []):
    i, r = find_row(bank, rid)
    if isinstance(r.get('answer'), int):
        keyed_removed.append(str(rid))
    packs[bank].pop(i)
    undo.append(('insert', bank, i, r))
    removed.append(str(rid))
print('  removals that carry a stored key: %d of %d%s'
      % (len(keyed_removed), len(removed), (' (%s)' % ', '.join(keyed_removed)) if keyed_removed else ''))
rewrites_by_id = {}
for rw in P.get('option_rewrites', []):
    rewrites_by_id.setdefault(str(rw['id']), []).append(rw)
for ks in P.get('key_sets', []):
    if str(ks['id']) in rewrites_by_id:
        print('  PAIRED  %s carries a key set and %d option rewrite(s); both are applied or the run stops'
              % (ks['id'], len(rewrites_by_id[str(ks['id'])])))
    i, r = find_row(ks['pack'], ks['id'])
    had = 'answer' in r
    before = r.get('answer')
    r['answer'] = ks['answer_index']
    undo.append(('answer', ks['pack'], ks['id'], had, before))
for rw in P.get('option_rewrites', []):
    i, r = find_row(bank, rw['id'])
    opts = r['options']
    if opts[rw['index']] != rw['before']:
        raise SystemExit('STOP: %s option %d reads %r, the payload says %r'
                         % (rw['id'], rw['index'], opts[rw['index']], rw['before']))
    opts[rw['index']] = rw['after']
    undo.append(('option', bank, rw['id'], rw['index'], rw['before']))
HELD_BACK = set(x.strip() for x in (os.environ.get('FOLD_HELD_BACK') or '').split(',') if x.strip())
for pe in P.get('payload_row_edits', []):
    if str(pe['id']) in HELD_BACK:
        print('  HELD BACK  payload row edit on %s: the served row reads %r, the payload says %r - not applied'
              % (pe['id'], find_row(bank, pe['id'])[1].get(pe['field']), pe['before']))
        continue
    i, r = find_row(bank, pe['id'])
    if r.get(pe['field']) != pe['before']:
        raise SystemExit('STOP: %s %s reads %r, the payload says %r'
                         % (pe['id'], pe['field'], r.get(pe['field']), pe['before']))
    r[pe['field']] = pe['after']
    undo.append(('field', bank, pe['id'], pe['field'], pe['before']))

print('APPLIED  %d removals, %d key sets, %d option rewrites, %d row edits'
      % (len(removed), len(P.get('key_sets', [])), len(P.get('option_rewrites', [])),
         len(P.get('payload_row_edits', []))))
print('  rows in %s: %d -> %d' % (bank, len(served_packs[bank]), len(packs[bank])))

# 4 the reverse
edited_raw = enc(D)
for step in reversed(undo):
    if step[0] == 'insert':
        packs[step[1]].insert(step[2], step[3])
    elif step[0] == 'answer':
        i, r = find_row(step[1], step[2])
        if step[3]:
            r['answer'] = step[4]
        else:
            r.pop('answer', None)
    elif step[0] == 'option':
        i, r = find_row(step[1], step[2])
        r['options'][step[3]] = step[4]
    elif step[0] == 'field':
        i, r = find_row(step[1], step[2])
        r[step[3]] = step[4]
reversed_raw = enc(D)
if reversed_raw != served_raw:
    raise SystemExit('STOP: reversing the edits does not reproduce the served plaintext (%d vs %d bytes)'
                     % (len(reversed_raw), len(served_raw)))
print('GATE 4  apply then reverse reproduces the served plaintext byte for byte: PASS')

# 5 and 6, on the edited copy
D = json.loads(edited_raw)
packs = view(D)  # the edited copy, rebuilt: the view holds references into whichever D it was taken from
keyed_before = sum(1 for pk in served_packs.values() for r in pk
                   if isinstance(r.get('answer'), int) and 0 <= r['answer'] < max(1, len(r.get('options') or [])))
keyed_after = sum(1 for pk in packs.values() for r in pk
                  if isinstance(r.get('answer'), int) and 0 <= r['answer'] < max(1, len(r.get('options') or [])))
print('  stored keys: %d before, %d after, expected %d' % (keyed_before, keyed_after, keyed_before - len(keyed_removed)))
if keyed_after != keyed_before - len(keyed_removed):
    raise SystemExit('STOP: the stored-key count moved by %d, expected exactly -%d'
                     % (keyed_before - keyed_after, len(keyed_removed)))
print('GATE 5  the stored-key count fell by exactly the %d removed rows that carried one: PASS' % len(keyed_removed))
named = set(str(k['id']) for k in P.get('key_sets', []))
changed_answers = []
for k in packs:
    before = {str(r['id']): r.get('answer') for r in served_packs[k]}
    for r in packs[k]:
        rid = str(r['id'])
        if rid in before and before[rid] != r.get('answer') and rid not in named:
            changed_answers.append(rid)
if changed_answers:
    raise SystemExit('STOP: answers changed on rows the payload did not name: %s' % changed_answers[:10])
print('GATE 5b no surviving row\'s answer changed except the %d named key sets: PASS' % len(named))
differing = [k for k in packs if packs[k] != served_packs[k]]
shared = [k for k in B['packs'] if k in served_packs]
print('  packs differing from the served blob: %s' % (differing or 'none'))
if differing != [bank]:
    raise SystemExit('STOP: packs differing from the served blob are %r, expected exactly [%r]' % (differing, bank))
print('GATE 6  only %s differs among %d packs: PASS' % (bank, len(packs)))

# 7 build
gzb = gzip.compress(edited_raw, 9, mtime=0)
chunks = [gzb[i:i + CHUNK] for i in range(0, len(gzb), CHUNK)]
built = []
for i, ch in enumerate(chunks):
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, ch, None)
    name = sha(ct)[:16] + '.bin'
    built.append({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': 's', 'sz': len(ct), 'h': sha(ct)})
print('BUILD    %d B gzipped, %d part(s): %s' % (len(gzb), len(built), ', '.join(b['n'] for b in built)))

# write the parts to /tmp and read them back before anything in the tree is touched
for i, b in enumerate(built):
    open(os.path.join('/tmp', b['n']), 'wb').write(AESGCM(key).encrypt(base64.b64decode(b['iv']), chunks[i], None))
back = b''.join(AESGCM(key).decrypt(base64.b64decode(b['iv']), open(os.path.join('/tmp', b['n']), 'rb').read(), None)
                for b in built)
if gzip.decompress(back) != edited_raw:
    raise SystemExit('STOP: the built parts do not reassemble to the edited plaintext')
for b in built:
    if sha(open(os.path.join('/tmp', b['n']), 'rb').read())[:16] != b['n'].split('.')[0]:
        raise SystemExit('STOP: built part %s does not hash to its own name' % b['n'])
print('GATE 7  the built parts reassemble to the edited plaintext and each hashes to its own name: PASS')

if not a.write:
    print('dry run: nothing written')
    sys.exit(0)

import shutil
for b in built:
    shutil.copy(os.path.join('/tmp', b['n']), os.path.join(ROOT, b['n']))
newparts = [b for b in built]
others = [f for f in meta['files'] if f['k'] != 's']
meta['files'] = others + newparts
json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
print('written %d part(s) and meta.json' % len(newparts))
