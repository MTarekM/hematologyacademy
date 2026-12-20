#!/usr/bin/env python3
"""Fold stem repairs: replace stem on each named row and touch nothing else.

A STEM-ONLY FOLD IS PROVEN BY WHAT DID NOT MOVE. For every folded id, every field except stem must be
byte-identical to the row it replaced, and every other row in the bank must be untouched; the reversal must
reproduce the served chunk byte for byte. Before writing, the row must be the row the payload was built on:
its ask, its key index, and the character count the payload declares for the old stem plus ask.

The registry carries built_against, the sha256 of the chunk it describes, and the publish refuses when the
generator's own claim disagrees with the chunk it produced.

usage: fold_token_repairs_2026-12-16.py --payload F --expect-sha F=SHA [--payload ...] --expect-bank-sha B [--write]
"""
import argparse, collections, copy, datetime, hashlib, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
GEN = 'dev/fold_token_repairs_2026-12-16.py'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument('--payload', action='append', required=True)
ap.add_argument('--expect-sha', action='append', required=True, help='PATH=SHA256, one per payload')
ap.add_argument('--expect-bank-sha', required=True)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

declared = {}
for pair in a.expect_sha:
    if '=' not in pair:
        raise SystemExit('REFUSING: --expect-sha takes PATH=SHA256, got %r' % pair)
    p, s = pair.rsplit('=', 1)
    declared[os.path.abspath(p)] = s
for p in a.payload:
    if os.path.abspath(p) not in declared:
        raise SystemExit('REFUSING: no --expect-sha for %s' % p)
    got = sha256(p)
    if got != declared[os.path.abspath(p)]:
        raise SystemExit('REFUSING: %s hashes to %s, the declared sha is %s'
                         % (os.path.basename(p), got[:16], declared[os.path.abspath(p)][:16]))

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
if len(names) != 1:
    raise SystemExit('STOP: index.html names %r chunks' % sorted(names))
served_name = names.pop()
bank = sha256(os.path.join(ROOT, served_name))
if bank != a.expect_bank_sha:
    raise SystemExit('REFUSING: the payloads were built on bank %s, the served chunk is %s (%s).'
                     % (a.expect_bank_sha[:16], bank[:16], served_name))
print('bank %s matches the served chunk %s' % (bank[:16], served_name))

raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
items = json.loads(raw[len('window.__UGDATA='):])
ORIG = copy.deepcopy(items)
by = {x['id']: x for x in items}
print('served %d items' % len(items))

rows, seen = [], {}
for p in a.payload:
    d = json.load(open(p, encoding='utf-8'))
    rs = d['rows'] if isinstance(d.get('rows'), list) else [d]
    print('  %s: %d row(s), sha %s' % (os.path.basename(p), len(rs), sha256(p)[:16]))
    for r in rs:
        if r['id'] in seen:
            raise SystemExit('REFUSING: %s appears in %s and %s' % (r['id'], seen[r['id']], os.path.basename(p)))
        seen[r['id']] = os.path.basename(p)
        rows.append(r)

before, bad = {}, []
for r in rows:
    rid, sv = r['id'], by.get(r['id'])
    if sv is None:
        bad.append('%s: not served' % rid); continue
    ask = r['ask']
    checks = [('ask', sv.get('ask') == ask, sv.get('ask'), ask),
              ('key index', sv.get('answer') == r['key_index'], sv.get('answer'), r['key_index']),
              ('old length', len(sv.get('stem') or '') + len(ask) == r['old_chars'],
               len(sv.get('stem') or '') + len(ask), r['old_chars']),
              ('new length', len(r['new_stem']) + len(ask) == r['new_chars'],
               len(r['new_stem']) + len(ask), r['new_chars']),
              ('stem actually changes', sv.get('stem') != r['new_stem'], '', '')]
    for label, ok, got, want in checks:
        if not ok:
            bad.append('%s: %s is %r, the payload declares %r' % (rid, label, got, want))
    before[rid] = copy.deepcopy(sv)
if bad:
    for b in bad[:20]:
        print('  REFUSED %s' % b)
    raise SystemExit('REFUSING: %d check(s) failed across %d row(s); nothing written' % (len(bad), len(rows)))
print('GATES  %d rows: ask, key index, old length and new length all agree with the served row: PASS' % len(rows))

for r in rows:
    by[r['id']]['stem'] = r['new_stem']

items = copy.deepcopy(ORIG)
if 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False) != raw:
    raise SystemExit('STOP: the reversal does not reproduce the served chunk')
print('REVERSAL  restoring the old rows reproduces the served chunk byte for byte: PASS')

moved = []
for rid, old in before.items():
    new = by[rid]
    if set(new) != set(old):
        moved.append('%s: field set changed' % rid)
    for k in old:
        if k != 'stem' and json.dumps(old[k], sort_keys=True, ensure_ascii=False) != json.dumps(new[k], sort_keys=True, ensure_ascii=False):
            moved.append('%s: %s moved' % (rid, k))
others = [x['id'] for x in items if x['id'] not in before and
          json.dumps(x, sort_keys=True, ensure_ascii=False) != json.dumps(ORIG[[y['id'] for y in ORIG].index(x['id'])], sort_keys=True, ensure_ascii=False)]
print('  fields other than stem that moved on the folded rows: %d' % len(moved))
print('  rows outside the payload that changed: %d' % len(others))
if moved or others:
    raise SystemExit('STOP: the fold was not stem-only')

seg = lambda s: len([p for p in re.split(r'(?:^|\s)[A-E]:\s', str(s or '')) if p.strip()])
short = [x['id'] for x in items if seg(x.get('distractors')) < len(x.get('options') or [])]
print('  rows whose distractor segments are fewer than their options: %d of %d' % (len(short), len(items)))
if short:
    raise SystemExit('STOP: %d rows lost a distractor segment' % len(short))

chunk = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
name = 'step1-%s.js' % hashlib.sha256(chunk.encode()).hexdigest()[:16]
chunk_sha = hashlib.sha256(chunk.encode()).hexdigest()
cnt = collections.Counter(x.get('chapter') for x in items)
reg = {'generated_by': GEN, 'built_against': chunk_sha, 'items': len(items),
       'banks': {'ug': {'items': len(items),
                        'sections': [{'sec': 'ug', 'modules': [{'ch': k, 'count': v} for k, v in cnt.most_common()], 'total': len(items)}],
                        'packed_by': GEN}}}
regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
regname = 'registry-%s.js' % hashlib.sha256(regtext.encode()).hexdigest()[:16]
# THE PROVENANCE CHECK THE REGISTRY CAN FAIL. If the generator's own name claims a removal, the chunk it
# describes must not still carry the field; a registry that names a change the bank does not contain is the
# one defect a reader would trust it to rule out.
if 'strip_option_notes' in GEN and 'option_notes' in chunk:
    raise SystemExit('STOP: the registry would name a strip while the chunk still carries option_notes')
if json.loads(json.dumps(reg))['built_against'] != chunk_sha:
    raise SystemExit('STOP: built_against does not name the chunk')
print('BUILD  chunk %s (%d chars, sha %s), registry %s' % (name, len(chunk), chunk_sha[:16], regname))
if not a.write:
    print('dry run: nothing written')
    sys.exit(0)

open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
html2 = html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
nb = os.path.getsize(os.path.join(ROOT, name))
banks = sorted(set(re.findall(r's2data-[0-9a-f]+\.js', html)))
bb = os.path.getsize(os.path.join(ROOT, banks[0]))
total = nb + bb
gz = (len(zlib.compress(open(os.path.join(ROOT, name), 'rb').read(), 9))
      + len(zlib.compress(open(os.path.join(ROOT, banks[0]), 'rb').read(), 9)))
for rx, rep in [(r'step1-[0-9a-f]{16}\.js [\d,]+ B', '%s %s B' % (name, format(nb, ','))),
                (r'[\d,]+ B on disk, [\d,]+ B together', '%s B on disk, %s B together' % (format(bb, ','), format(total, ','))),
                (r'[\d,]+ B of that is what', '%s B of that is what' % format(gz, ',')),
                (r'the [\d.,]+ (?:MB|B) cannot compete', 'the %s B cannot compete' % format(total, ','))]:
    html2, n = re.subn(rx, rep, html2, count=1)
    if n != 1:
        raise SystemExit('STOP: the page comment no longer carries %r' % rx)
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
nxt = next_build(ROOT)
bump_label(ROOT, nxt)
write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
print('  label %s' % nxt)
back = {x['id']: x for x in json.loads(open(os.path.join(ROOT, name), encoding='utf-8').read()[len('window.__UGDATA='):])}
for r in rows:
    print('  READ BACK %-12s stem %4d -> %4d | ask unchanged: %s | answer %r | options %d'
          % (r['id'], len(before[r['id']]['stem']), len(back[r['id']]['stem']),
             back[r['id']]['ask'] == before[r['id']]['ask'], back[r['id']]['answer'], len(back[r['id']]['options'])))
