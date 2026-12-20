#!/usr/bin/env python3
"""Re-key MRCP2-PHARM-170..265 so the answer is not A on every row.

THE CONTRACT IS THE PERMUTATION, NOT A ROW IMAGE. The lane could not decrypt the served pack, so its
payload rows are the lane's copy, not what is served. This applies the payload's permutation to the
SERVED text: options and their notes move together, the answer re-indexes, and every other field of the
served row is left exactly as it is.

The permutation is recovered per row by matching the payload's after-options against the served options by
text - all 96 rows map exactly - so a row whose served text has drifted is refused rather than reordered
against the wrong ordering.

usage: reshuffle_mrcp2_pharm_96_2026-12-18.py --payload F --manifest CSV --write
"""
import argparse, base64, gzip, json, os, re, sys

ROOT = '/downloads/z299'
LETTERS = 'ABCDE'
NOTE = re.compile(r'(?:^|\s)([A-E]):\s*')


def parse_notes(d):
    parts = NOTE.split(d or '')
    out = {}
    for i in range(1, len(parts) - 1, 2):
        out[parts[i]] = parts[i + 1].strip()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    import csv
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
    P = json.load(open(a.payload, encoding='utf-8'))
    man = {r['id']: r for r in csv.DictReader(open(a.manifest, encoding='utf-8'))}
    print('payload %d rows, seed %r' % (len(P['rows']), P['instrument'].get('seed')))

    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    part = [x for x in meta['files'] if x.get('k') == 'c:mrcp-items'][0]
    raw = AESGCM(key).decrypt(base64.b64decode(part['iv']), open(os.path.join(ROOT, part['n']), 'rb').read(), None)
    rows = json.loads(gzip.decompress(raw))
    by = {r['id']: r for r in rows}
    print('served pack %s, %d rows' % (part['n'], len(rows)))

    applied, refused = [], []
    for p in P['rows']:
        rid = p['id']; s = by.get(rid)
        if not s:
            refused.append((rid, 'not served')); continue
        S = s.get('options') or []; A = p.get('options') or []
        if len(S) != 5 or len(A) != 5:
            refused.append((rid, 'option count')); continue
        if any(x not in S for x in A) or len(set(A)) != 5:
            refused.append((rid, 'payload options do not map onto served text')); continue
        perm = [S.index(x) for x in A]              # new[i] = old[perm[i]]
        notes = parse_notes(s.get('distractors'))
        if len(notes) != 5:
            refused.append((rid, 'served distractors do not carry five lettered notes')); continue
        if int(man[rid]['new_answer']) != p['answer']:
            refused.append((rid, 'manifest and payload disagree on the new answer')); continue
        if s['answer'] != int(man[rid]['old_answer']):
            refused.append((rid, 'served answer is not the old_answer the manifest names')); continue
        applied.append((rid, perm, p['answer'], notes))

    print('identity: %d applied, %d refused' % (len(applied), len(refused)))
    for r in refused[:8]:
        print('  REFUSED %-18s %s' % r)

    before_pairs = {}
    for rid, perm, ans, notes in applied:
        s = by[rid]
        before_pairs[rid] = sorted(zip(s['options'], [notes[c] for c in LETTERS]))
    for rid, perm, ans, notes in applied:
        s = by[rid]
        s['options'] = [s['options'][i] for i in perm]
        moved = [notes[LETTERS[i]] for i in perm]
        s['distractors'] = ' '.join('%s: %s' % (LETTERS[i], moved[i]) for i in range(5))
        s['answer'] = ans
        after = sorted(zip(s['options'], [moved[i] for i in range(5)]))
        if after != before_pairs[rid]:
            raise SystemExit('STOP: %s changed the (option, note) multiset' % rid)
        if moved[ans] != notes[LETTERS[perm[ans]]]:
            raise SystemExit('STOP: %s note does not follow its option' % rid)

    tranche = [by[r] for r, _, _, _ in applied]
    dist = {L: sum(1 for r in tranche if r['answer'] == i) for i, L in enumerate(LETTERS)}
    run = best = 0; last = None
    for r in rows:
        if r['id'] in {x for x, _, _, _ in applied}:
            if r['answer'] == last: run += 1
            else: run = 1; last = r['answer']
            best = max(best, run)
    print('after: distribution %r | longest same-key run in the tranche %d' % (dist, best))
    if len(rows) != 8277:
        raise SystemExit('STOP: row count %d' % len(rows))
    if not a.write:
        print('dry run: nothing written'); return
    out = json.dumps(rows, separators=(',', ':'), ensure_ascii=False).encode()
    blob = gzip.compress(out, 9)
    iv = os.urandom(12)
    import hashlib
    ct = AESGCM(key).encrypt(iv, blob, None)
    name = '%s.bin' % hashlib.sha256(ct).hexdigest()[:16]
    open(os.path.join(ROOT, name), 'wb').write(ct)
    old = part['n']
    part.update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()})
    json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
    print('written %s (%d B), was %s' % (name, len(ct), old))
    json.dump({'part': name, 'old': old, 'applied': [x[0] for x in applied], 'dist': dist, 'run': best},
              open('/tmp/mrcp_fold.json', 'w'))


if __name__ == '__main__':
    main()
