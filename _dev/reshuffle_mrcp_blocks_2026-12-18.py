#!/usr/bin/env python3
"""Re-key a block of served MRCP rows whose answers sit on one index.

THE CONTRACT, the same one the 96-row tranche used: a permutation applied to the SERVED text. Options and
their notes move together, the answer re-indexes to wherever the correct option lands, and every other
field of the served row is untouched. The (option, note) multiset is asserted unchanged per row, so a
permutation can reorder but can never rewrite.

The target key position comes from a balanced, seeded sequence with no run longer than two, so the result
is reproducible from the seed and the distribution is even by construction rather than by luck.

usage: reshuffle_mrcp_blocks_2026-12-18.py --blocks MRCP2-CV,MRCP2-DERM --seed S [--write]
"""
import argparse, base64, gzip, hashlib, json, os, random, re, sys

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
    ap.add_argument('--blocks', required=True)
    ap.add_argument('--seed', default='MRCP-KEYPOS-2026-12-18-v1')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()]
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    part = [x for x in meta['files'] if x.get('k') == 'c:mrcp-items'][0]
    rows = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(part['iv']),
                                                          open(os.path.join(ROOT, part['n']), 'rb').read(), None)))
    print('pack %s, %d rows, seed %r, blocks %r' % (part['n'], len(rows), a.seed, blocks))
    targets = {}
    for b in blocks:
        rs = [r for r in rows if r['id'].rsplit('-', 1)[0] == b]
        print('  %-14s %4d rows  answers %r' % (b, len(rs), {L: sum(1 for r in rs if r.get('answer') == i) for i, L in enumerate(LETTERS)}))
        # balanced target sequence, no run longer than 2
        rnd = random.Random(a.seed + '|' + b)
        seq = []
        while len(seq) < len(rs):
            pool = [0, 1, 2, 3, 4]
            rnd.shuffle(pool)
            for x in pool:
                if len(seq) >= len(rs):
                    break
                if len(seq) >= 2 and seq[-1] == seq[-2] == x:
                    pool2 = [y for y in pool if y != x]
                    if pool2:
                        x = pool2[0]
                seq.append(x)
        # trim runs of three
        for i in range(2, len(seq)):
            if seq[i] == seq[i - 1] == seq[i - 2]:
                for j in range(5):
                    if j != seq[i]:
                        seq[i] = j
                        break
        targets[b] = seq
    applied, refused = [], []
    for b in blocks:
        rs = [r for r in rows if r['id'].rsplit('-', 1)[0] == b]
        for r, tgt in zip(rs, targets[b]):
            cur = r.get('answer')
            if not isinstance(cur, int) or not (0 <= cur < 5):
                refused.append((r['id'], 'answer is not an index')); continue
            notes = parse_notes(r.get('distractors'))
            if len(notes) != 5:
                refused.append((r['id'], 'distractors do not carry five lettered notes')); continue
            if len(r.get('options') or []) != 5:
                refused.append((r['id'], 'option count')); continue
            rest = [i for i in range(5) if i != cur]
            random.Random(a.seed + '|' + r['id']).shuffle(rest)
            # build perm: position tgt receives the correct option; the others fill the rest in order
            perm = [None] * 5
            perm[tgt] = cur
            others = [i for i in range(5) if i != tgt]
            for slot, src in zip(others, rest):
                perm[slot] = src
            applied.append((r, perm, tgt, notes))
    print('identity: %d applied, %d refused' % (len(applied), len(refused)))
    for x in refused[:6]:
        print('  REFUSED %-20s %s' % x)
    for r, perm, tgt, notes in applied:
        before = sorted(zip(r['options'], [notes[c] for c in LETTERS]))
        r['options'] = [r['options'][i] for i in perm]
        moved = [notes[LETTERS[i]] for i in perm]
        r['distractors'] = ' '.join('%s: %s' % (LETTERS[i], moved[i]) for i in range(5))
        r['answer'] = tgt
        if sorted(zip(r['options'], moved)) != before:
            raise SystemExit('STOP: %s changed the (option, note) multiset' % r['id'])
        if moved[tgt] != notes[LETTERS[perm[tgt]]]:
            raise SystemExit('STOP: %s note did not follow its option' % r['id'])
    for b in blocks:
        rs = [r for r in rows if r['id'].rsplit('-', 1)[0] == b]
        dist = {L: sum(1 for r in rs if r['answer'] == i) for i, L in enumerate(LETTERS)}
        run = best = 0; last = None
        for r in rs:
            if r['answer'] == last: run += 1
            else: run = 1; last = r['answer']
            best = max(best, run)
        print('  AFTER %-14s %r longest run %d' % (b, dist, best))
    if len(rows) != 8277:
        raise SystemExit('STOP: row count %d' % len(rows))
    if not a.write:
        print('dry run: nothing written'); return
    out = json.dumps(rows, separators=(',', ':'), ensure_ascii=False).encode()
    blob = gzip.compress(out, 9)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, blob, None)
    name = '%s.bin' % hashlib.sha256(ct).hexdigest()[:16]
    open(os.path.join(ROOT, name), 'wb').write(ct)
    old = part['n']
    part.update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()})
    json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w'), separators=(',', ':'))
    print('written %s (%d B), was %s' % (name, len(ct), old))
    json.dump({'part': name, 'old': old}, open('/tmp/mrcp_trio.json', 'w'))


if __name__ == '__main__':
    main()
