#!/usr/bin/env python3
"""fold_thirty_labels_v2_2026-12-16: repair the label-where-an-identifier-belongs rows in the ASH image banks.

The payload is the thirty-label repair file. Its rows carry one of three actions:
  B  replace the option text at replace_option_index with the entity the plate shows (the served option
     there reads label_as_served, which is an ASH title - a stain name, a figure caption - not an answer)
  A  re-key: the option at re_key_to_index already reads the entity, so the answer index moves to it
  C  retire: remove the row, because the figure carries no morphological finding for a card to key

Gates, each a hard stop, in the order they run:
  1 the served s parts verify against meta `h`, reassemble, and re-serialise byte for byte
  2 every row resolves to exactly one served row by (id, qn) inside the bank it names
  3 every before-value holds: the served option at the index equals the payload's stated text
  4 apply, then reverse in reverse order, and the bytes must equal the served plaintext exactly
  5 the stored-key count moves by exactly the number of A rows minus the C rows that carried a key
  6 only the banks the payload names differ; every other bank compares identical
  7 the built parts decrypt, reassemble to the edited plaintext, and each hashes to its own name

usage: fold_thirty_labels_v2_2026-12-16.py --payload FILE [--write]
"""
import argparse, base64, copy, gzip, hashlib, json, os, shutil, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CHUNK = 4194320
enc = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()
sha = lambda b: hashlib.sha256(b).hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument('--payload', required=True)
ap.add_argument('--expect-sha', required=True,
                help='sha256 of the payload, as declared when the file was sent. Required: a fold input '
                     'that did not arrive with a declared sha is not a fold input.')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

key = base64.b64decode(open(KEYFILE).read().strip())
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
sparts = [f for f in meta['files'] if f['k'] == 's']
if not sparts:
    raise SystemExit('STOP: meta.json carries no s parts')

blob = b''
for f in sparts:
    raw = open(os.path.join(ROOT, f['n']), 'rb').read()
    if sha(raw) != f['h'] or sha(raw)[:16] != f['n'].split('.')[0]:
        raise SystemExit('STOP: served part %s does not match its own name and h' % f['n'])
    blob += AESGCM(key).decrypt(base64.b64decode(f['iv']), raw, None)
    print('  part %s %d B sha %s' % (f['n'], len(raw), sha(raw)[:16]))
served_raw = gzip.decompress(blob)
D = json.loads(served_raw)
print('served   %d s parts, %d B plaintext, %d top keys' % (len(sparts), len(served_raw), len(D)))
if enc(D) != served_raw:
    raise SystemExit('STOP: the served plaintext does not re-serialise byte for byte')
print('GATE 1  the served plaintext re-serialises byte for byte: PASS')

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
print('  banks %d, rows %d' % (len(packs), sum(len(x) for x in packs.values())))

got = sha(open(a.payload, 'rb').read())
if got != a.expect_sha:
    raise SystemExit('REFUSING: payload sha256 is %s, the declared sha is %s. A fold input must hash to the '
                     'sha declared when it was sent; a path named in prose is not a file to go and fetch.'
                     % (got[:16], a.expect_sha[:16]))
print('payload  %s sha %s matches the declared sha' % (a.payload.split('/')[-1], got[:16]))
P = json.load(open(a.payload))
rows = P['rows']
def find_row(bank, rid, qn):
    hits = [(i, r) for i, r in enumerate(packs[bank])
            if str(r.get('id')) == str(rid) and str(r.get('qn')) == str(qn)]
    if len(hits) != 1:
        raise SystemExit('STOP: %s/%s resolves to %d rows in %s' % (rid, qn, len(hits), bank))
    return hits[0]
print('GATE 2  resolving %d payload rows' % len(rows))
for x in rows:
    find_row(x['section'], x['id'], x['qn'])
print('GATE 2  every row resolves to exactly one served row: PASS')

undo = []
applied = {'B': 0, 'A': 0, 'C': 0}
keyed_added = 0
keyed_removed = 0
for x in rows:
    i, r = find_row(x['section'], x['id'], x['qn'])
    if x['action'] == 'B':
        idx = x['replace_option_index']
        opts = r.get('options') or []
        if 'served_options' in x and opts != x['served_options']:
            raise SystemExit('STOP: %s served option set is not the one the payload quotes' % x['id'])
        if idx >= len(opts) or opts[idx] != x['label_as_served']:
            raise SystemExit('STOP: %s option %d reads %r, the payload says %r'
                             % (x['id'], idx, opts[idx] if idx < len(opts) else '<missing>',
                                x['label_as_served']))
        opts[idx] = x.get('proposed_key') or x['replace_option_with']
        undo.append(('option', x['section'], x['id'], x['qn'], idx, x['label_as_served']))
        if x.get('proposed_explanation'):
            had = r.get('explanation')
            r['explanation'] = x['proposed_explanation']
            undo.append(('expl', x['section'], x['id'], x['qn'], had))
        applied['B'] += 1
    elif x['action'] == 'A':
        idx = x['re_key_to_index']
        opts = r.get('options') or []
        # the quoted option set is checked BEFORE any edit to this row, or a trim would make the row
        # disagree with the set the payload quotes and the gate would refuse its own work
        if 'served_options' in x and opts != x['served_options']:
            raise SystemExit('STOP: %s served option set is not the one the payload quotes' % x['id'])
        target = x.get('re_key_to_option') or x.get('proposed_key')
        if idx >= len(opts):
            raise SystemExit('STOP: %s has no option %d' % (x['id'], idx))
        if opts[idx] != target:
            # an A row may also carry a trim: the served option is the payload's old_proposal text and
            # the proposed key is its shorter form. Only that exact pair is accepted.
            op = x.get('old_proposal') or {}
            if op.get('text') == opts[idx] and target:
                undo.append(('option', x['section'], x['id'], x['qn'], idx, opts[idx]))
                opts[idx] = target
            else:
                raise SystemExit('STOP: %s option %d reads %r, the payload says %r'
                                 % (x['id'], idx, opts[idx], target))
        had = r.get('answer')
        if had == idx:
            raise SystemExit('STOP: %s already points at %d; the payload proposes no change' % (x['id'], idx))
        r['answer'] = idx
        undo.append(('answer', x['section'], x['id'], x['qn'], had))
        if x.get('proposed_explanation'):
            exp = r.get('explanation')
            r['explanation'] = x['proposed_explanation']
            undo.append(('expl', x['section'], x['id'], x['qn'], exp))
        if not isinstance(had, int):
            keyed_added += 1
        applied['A'] += 1
    elif x['action'] == 'C':
        if not x.get('retire'):
            raise SystemExit('STOP: %s is action C without retire=true' % x['id'])
        if isinstance(r.get('answer'), int):
            keyed_removed += 1
        packs[x['section']].pop(i)
        undo.append(('insert', x['section'], i, r))
        applied['C'] += 1
    else:
        raise SystemExit('STOP: %s carries unknown action %r' % (x['id'], x['action']))
print('GATE 3  every before-value held: PASS')
print('APPLIED  %(B)d option rewrites, %(A)d re-keys, %(C)d retirements' % applied)
print('  rows %d -> %d (removed %d)' % (sum(len(v) for v in served_packs.values()),
                                        sum(len(v) for v in packs.values()), applied['C']))

edited_raw = enc(D)
for step in reversed(undo):
    if step[0] == 'insert':
        packs[step[1]].insert(step[2], step[3])
    elif step[0] == 'option':
        _, bank, rid, qn, idx, before = step
        find_row(bank, rid, qn)[1]['options'][idx] = before
    elif step[0] == 'expl':
        _, bank, rid, qn, before = step
        find_row(bank, rid, qn)[1]['explanation'] = before
    elif step[0] == 'answer':
        _, bank, rid, qn, before = step
        r = find_row(bank, rid, qn)[1]
        if before is None:
            r.pop('answer', None)
        else:
            r['answer'] = before
if enc(D) != served_raw:
    raise SystemExit('STOP: reversing the edits does not reproduce the served plaintext (%d vs %d bytes)'
                     % (len(enc(D)), len(served_raw)))
print('GATE 4  apply then reverse reproduces the served plaintext byte for byte: PASS')

D = json.loads(edited_raw)
packs = view(D)
keyed = lambda pk: sum(1 for rs in pk.values() for r in rs
                       if isinstance(r.get('answer'), int) and 0 <= r['answer'] < max(1, len(r.get('options') or [])))
kb, ka = keyed(served_packs), keyed(packs)
print('  stored keys %d before, %d after, expected %d' % (kb, ka, kb + keyed_added - keyed_removed))
if ka != kb + keyed_added - keyed_removed:
    raise SystemExit('STOP: the stored-key count moved by %d, expected +%d -%d'
                     % (ka - kb, keyed_added, keyed_removed))
print('GATE 5  the stored-key count moved by exactly +%d -%d: PASS' % (keyed_added, keyed_removed))

named = sorted({x['section'] for x in rows})
differing = sorted(k for k in packs if packs[k] != served_packs[k])
print('  banks named by the payload: %d; banks differing: %d' % (len(named), len(differing)))
if differing != named:
    raise SystemExit('STOP: differing banks %r are not exactly the named banks %r' % (differing, named))
print('GATE 6  only the named banks differ: PASS')

# length asymmetry, measured on the edited rows, reported rather than acted on
asym = []
for x in rows:
    if x['action'] != 'B':
        continue
    r = find_row(x['section'], x['id'], x['qn'])[1]
    opts = r['options']
    others = [len(o) for j, o in enumerate(opts) if j != x['replace_option_index']]
    asym.append((x['id'], len(opts[x['replace_option_index']]), max(others)))
over = [t for t in asym if t[1] > t[2]]
print('  key-length asymmetry: on %d of %d rewritten rows the new option is longer than the longest distractor'
      % (len(over), len(asym)))
for t in sorted(over, key=lambda t: -(t[1] - t[2]))[:5]:
    print('    %s key %d chars vs longest distractor %d' % t)

gzb = gzip.compress(edited_raw, 9, mtime=0)
chunks = [gzb[i:i + CHUNK] for i in range(0, len(gzb), CHUNK)]
built = []
for i, ch in enumerate(chunks):
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, ch, None)
    built.append({'n': sha(ct)[:16] + '.bin', 'iv': base64.b64encode(iv).decode(), 'k': 's',
                  'sz': len(ct), 'h': sha(ct)})
print('BUILD    %d B gzipped, %d part(s): %s' % (len(gzb), len(built), ', '.join(b['n'] for b in built)))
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

for b in built:
    shutil.copy(os.path.join('/tmp', b['n']), os.path.join(ROOT, b['n']))
meta['files'] = [f for f in meta['files'] if f['k'] != 's'] + built
json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
print('written %d part(s) and meta.json' % len(built))
