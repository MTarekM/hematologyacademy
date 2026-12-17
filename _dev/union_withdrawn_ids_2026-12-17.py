#!/usr/bin/env python3
"""Build one union list of every withdrawn id from both record files, so no lane reads a half-record.

Two files record removals from the served pack: the withdraw ledgers (ids a person chose to drop) and
the duplicate ledger (pair removals, one row per withdrawn id with its survivor and reason). They share
one id namespace, so a lane reading only one of them sees a complete-looking record with removals
missing. That is how a writer lane reported three ids as unrecorded when they were in the other file.

This generates the union rather than maintaining a third hand-typed copy, and prints how many ids came
from each source so a short source shows up as a number instead of as silence.

Only SAME-PART rows of the duplicate ledger are removals. A CROSS-PART row is a live, valid row and is
not withdrawn, so it is counted and reported but never written to the union.

usage: union_withdrawn_ids_2026-12-17.py [--out PATH]
"""
import argparse, csv, os

WITHDRAW_LEDGERS = ['/tmp/withdraw-ledger2.tsv', '/tmp/withdraw-ledger3.tsv', '/tmp/withdraw-ledger4.tsv']
DUP_LEDGER = '/downloads/duplicate-ledger-2026-12-17-4b4e1a1f.csv'

ap = argparse.ArgumentParser()
ap.add_argument('--out', default='/downloads/withdrawn-ids-union-2026-12-17.tsv')
a = ap.parse_args()

rows, per_source = [], {}
for f in WITHDRAW_LEDGERS:
    if not os.path.exists(f):
        per_source[os.path.basename(f)] = 'MISSING'
        continue
    lines = open(f, encoding='utf-8').read().splitlines()
    n = 0
    for ln in lines[1:]:
        if not ln.strip():
            continue
        c = ln.split('\t')
        if c[0].strip() and c[0].strip() != '-':
            rows.append((c[0].strip(), 'withdraw', os.path.basename(f), c[2].strip() if len(c) > 2 else ''))
            n += 1
    per_source[os.path.basename(f)] = n

dup_ok = dup_cross = 0
for r in csv.DictReader(open(DUP_LEDGER, encoding='utf-8')):
    if r['section'] == 'SAME-PART':
        rows.append((r['withdrawn_id'].strip(), 'duplicate', 'duplicate-ledger', r['reason'].strip()))
        dup_ok += 1
    else:
        dup_cross += 1
per_source['duplicate-ledger SAME-PART'] = dup_ok
per_source['duplicate-ledger CROSS-PART (kept, not a removal)'] = dup_cross

seen, union = set(), []
for i, kind, src, why in rows:
    if i in seen:
        continue
    seen.add(i)
    union.append((i, kind, src, why))

with open(a.out, 'w', encoding='utf-8') as fh:
    fh.write('withdrawn_id\tkind\tsource\treason\n')
    for u in sorted(union):
        fh.write('\t'.join(u) + '\n')

for k, v in per_source.items():
    print('%-52s %s' % (k, v))
print('rows read %d, unique ids %d, written %s (%d B)' % (len(rows), len(union), a.out, os.path.getsize(a.out)))
