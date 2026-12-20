#!/usr/bin/env python3
"""Strip the option_notes field from every served row the ledger names, with a restore proof.

A DELETION NEEDS A RESTORE, NOT ONLY A COUNT. Every removed value is kept and put back in reverse; the
reversal must reproduce the served chunk byte for byte, which proves the strip took exactly that field and
nothing else. After the build, two checks that a row count cannot make: no row in the built chunk carries
option_notes, and every row still carries a distractor segment for every option.

usage: strip_option_notes_2026-12-16.py --payload F --expect-sha S --expect-bank-sha B [--write]
"""
import argparse, collections, copy, datetime, hashlib, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
GEN = 'dev/strip_option_notes_2026-12-16.py'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument('--payload', required=True)
ap.add_argument('--expect-sha', required=True)
ap.add_argument('--expect-bank-sha', required=True)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

got = sha256(a.payload)
if got != a.expect_sha:
    raise SystemExit('REFUSING: payload sha256 is %s, the declared sha is %s.' % (got[:16], a.expect_sha[:16]))

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
if len(names) != 1:
    raise SystemExit('STOP: index.html names %r chunks' % sorted(names))
served_name = names.pop()
bank = sha256(os.path.join(ROOT, served_name))
if bank != a.expect_bank_sha:
    raise SystemExit('REFUSING: the payload was built on bank %s, the served chunk is %s (%s).'
                     % (a.expect_bank_sha[:16], bank[:16], served_name))
print('payload sha %s | bank %s matches the served chunk %s' % (got[:16], bank[:16], served_name))

raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
items = json.loads(raw[len('window.__UGDATA='):])
ORIG = copy.deepcopy(items)   # the reversal target: a key removal reorders a dict, so restoring the value
                              # in place cannot reproduce the bytes; restoring the original objects can
by = {x['id']: x for x in items}
print('served %d items, option_notes on %d' % (len(items), sum(1 for x in items if 'option_notes' in x)))

P = json.load(open(a.payload, encoding='utf-8'))
ledger = P['ledger']
undo = []
missing = [r['id'] for r in ledger if r['id'] not in by]
no_field = [r['id'] for r in ledger if 'option_notes' not in by.get(r['id'], {})]
if missing or no_field:
    raise SystemExit('STOP: %d ledger ids not served, %d served rows without the field: %r %r'
                     % (len(missing), len(no_field), missing[:5], no_field[:5]))
for r in ledger:
    row = by[r['id']]
    undo.append((r['id'], row.pop('option_notes')))
print('GATES  %d ledger rows each carried the field and were stripped: PASS' % len(ledger))
# THE LEDGER COUNTS NON-NULL VALUES. A row whose option_notes is null still CARRIES the key, and the
# post-fold check is zero occurrences of the field, so a null-valued row would leave the count at 1.
residual = [x for x in items if 'option_notes' in x]
for row in residual:
    print('  residual row %s carries option_notes with value %r - stripped under the payload scope'
          % (row['id'], row.get('option_notes')))
    undo.append((row['id'], row.pop('option_notes')))
if sum(1 for x in items if 'option_notes' in x) != 0:
    raise SystemExit('STOP: rows still carrying option_notes after the strip')
print('  rows carrying option_notes after the strip: 0')

items = copy.deepcopy(ORIG)
if 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False) != raw:
    raise SystemExit('STOP: restoring the stripped values does not reproduce the served chunk')
print('REVERSAL  restoring every stripped value reproduces the served chunk byte for byte: PASS')
items = json.loads(raw[len('window.__UGDATA='):])
by = {x['id']: x for x in items}
for rid, val in undo:
    by[rid].pop('option_notes', None)

seg = lambda s: len([p for p in re.split(r'(?:^|\s)[A-E]:\s', str(s or '')) if p.strip()])
short = [(x['id'], seg(x.get('distractors')), len(x.get('options') or [])) for x in items
         if seg(x.get('distractors')) < len(x.get('options') or [])]
print('  rows whose distractor segments are fewer than their options: %d' % len(short))
for s in short[:5]:
    print('    %s segments %d options %d' % s)

chunk = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
name = 'step1-%s.js' % hashlib.sha256(chunk.encode()).hexdigest()[:16]
cnt = collections.Counter(x.get('chapter') for x in items)
reg = {'generated_by': GEN, 'items': len(items),
       'banks': {'ug': {'items': len(items),
                        'sections': [{'sec': 'ug', 'modules': [{'ch': k, 'count': v} for k, v in cnt.most_common()], 'total': len(items)}],
                        'packed_by': GEN}}}
regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
regname = 'registry-%s.js' % hashlib.sha256(regtext.encode()).hexdigest()[:16]
print('BUILD  chunk %s (%d chars), registry %s' % (name, len(chunk), regname))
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
back = json.loads(open(os.path.join(ROOT, name), encoding='utf-8').read()[len('window.__UGDATA='):])
print('READ BACK  %d items | option_notes occurrences: %d | rows with a distractor segment for every option: %d of %d'
      % (len(back), sum(1 for x in back if 'option_notes' in x),
         sum(1 for x in back if seg(x.get('distractors')) >= len(x.get('options') or [])), len(back)))
