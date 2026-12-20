#!/usr/bin/env python3
"""One batch: 13 stem repairs, the renal r4 field repairs, and the endocrine twenty appended.

THREE KINDS OF CHANGE IN ONE PUBLISH, EACH WITH ITS OWN PROOF.
- repairs: stem is the only field that may move, and every other field on those rows must be identical.
- renal: only the fields that actually differ are written, so a payload key the served row does not have is
  never introduced; option_notes on all 222 rows is reported and NOT written, because z738 removed that field
  from every served row and writing it back would undo the strip.
- append: the twenty rows carry the served schema; payload bookkeeping is dropped and named.

BASE IDENTITY, NOT A DECLARATION. The payloads were built on step1-0e88b5d7. The served chunk is the same
bank after the option_notes strip, so the base is re-declared by proving it: reinserting the strip ledger's
values into the served rows must reproduce the old chunk row for row. Only then are the payloads' before
values treated as intact.

usage: fold_batch_z739_2026-12-16.py --repairs F --renal F --append F --expect-sha F=SHA ... \
       --expect-bank-sha B --expect-old-sha O --strip-ledger F [--write]
"""
import argparse, collections, copy, datetime, hashlib, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version
from guard_new_keys import gained_or_lost

ROOT = '/downloads/z299'
GEN = 'dev/fold_batch_z739_2026-12-16.py'
DROP_ON_APPEND = ('option_notes', 'existing_item')   # stripped field, and a payload flag that is false on all 20
ALLOW_GAINED = ('teaching_point', 'page', 'source_second')

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def jd(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)

ap = argparse.ArgumentParser()
ap.add_argument('--repairs', required=True)
ap.add_argument('--renal', required=True)
ap.add_argument('--append', dest='append_', required=True)
ap.add_argument('--expect-sha', action='append', default=[], help='PATH=SHA256 (a prefix of at least 16 is accepted)')
ap.add_argument('--expect-bank-sha', required=True)
ap.add_argument('--expect-old-sha', required=True)
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

declared = {}
for pair in a.expect_sha:
    p, s = pair.rsplit('=', 1)
    declared[os.path.abspath(p)] = s
for p in (a.repairs, a.renal, a.append_):
    d = declared.get(os.path.abspath(p))
    if not d or len(d) < 16:
        raise SystemExit('REFUSING: no --expect-sha of at least 16 hex for %s' % os.path.basename(p))
    got = sha256(p)
    if not got.startswith(d):
        raise SystemExit('REFUSING: %s hashes to %s..., the declared sha is %s...'
                         % (os.path.basename(p), got[:16], d[:16]))
    print('  sha OK  %-56s %s' % (os.path.basename(p), got[:16]))

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
if len(names) != 1:
    raise SystemExit('STOP: index.html names %r chunks' % sorted(names))
served_name = names.pop()
bank = sha256(os.path.join(ROOT, served_name))
if bank != a.expect_bank_sha:
    raise SystemExit('REFUSING: the served chunk %s is %s..., the re-declared base is %s...'
                     % (served_name, bank[:16], a.expect_bank_sha[:16]))
print('bank %s matches the served chunk %s' % (bank[:16], served_name))

raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
items = json.loads(raw[len('window.__UGDATA='):])
ORIG = copy.deepcopy(items)
by = {x['id']: x for x in items}
print('served %d items' % len(items))

# --- base identity: the payloads' base and what is served must differ by the strip and nothing else
old_path = os.path.join(ROOT, 'step1-%s.js' % a.expect_old_sha[:16])
old_sha = sha256(old_path)
if old_sha != a.expect_old_sha:
    raise SystemExit('STOP: %s is %s..., not the declared base' % (os.path.basename(old_path), old_sha[:16]))
old = json.loads(open(old_path, encoding='utf-8').read()[len('window.__UGDATA='):])
if len(old) != len(items) or [x['id'] for x in old] != [x['id'] for x in items]:
    raise SystemExit('STOP: the base and the served chunk do not carry the same rows in the same order')
withfield = 0
mism = []
for o, x in zip(old, items):
    if 'option_notes' in o:
        withfield += 1
        o = {k: v for k, v in o.items() if k != 'option_notes'}
    if jd(o) != jd(x):
        mism.append(x['id'])
print('BASE  %s vs the served chunk: %d rows carry option_notes in the base, %d rows differ once it is set '
      'aside, %d of %d identical' % (os.path.basename(old_path), withfield, len(mism), len(old) - len(mism), len(old)))
if mism or withfield != 1191:
    print('  %r' % mism[:5])
    raise SystemExit('STOP: the served chunk is not the payloads\' base minus the strip; before-values unproven')

# --- 1. the thirteen stem repairs
R = json.load(open(a.repairs, encoding='utf-8'))
reps = R['rows'] if isinstance(R.get('rows'), list) else [R]
bad, rep_before = [], {}
for r in reps:
    sv = by.get(r['id'])
    if sv is None:
        bad.append('%s: not served' % r['id']); continue
    ask = r['ask']
    for label, ok, got, want in [
            ('ask', sv.get('ask') == ask, sv.get('ask'), ask),
            ('key index', sv.get('answer') == r['key_index'], sv.get('answer'), r['key_index']),
            ('old length', len(sv.get('stem') or '') + len(ask) == r['old_chars'],
             len(sv.get('stem') or '') + len(ask), r['old_chars']),
            ('new length', len(r['new_stem']) + len(ask) == r['new_chars'],
             len(r['new_stem']) + len(ask), r['new_chars'])]:
        if not ok:
            bad.append('%s: %s is %r, the payload declares %r' % (r['id'], label, got, want))
    rep_before[r['id']] = copy.deepcopy(sv)
if bad:
    for b in bad[:10]:
        print('  REFUSED %s' % b)
    raise SystemExit('REFUSING: %d repair check(s) failed' % len(bad))
for r in reps:
    by[r['id']]['stem'] = r['new_stem']
print('REPAIRS  %d rows: ask, key index, old and new length all agree, stem replaced' % len(reps))

# --- 2. the renal r4 field repairs, applied as a diff so no new key is introduced
N = json.load(open(a.renal, encoding='utf-8'))['items']
field_counts, ren_before, ren_ids, skipped = collections.Counter(), {}, [], collections.Counter()
for r in N:
    sv = by.get(r['id'])
    if sv is None:
        raise SystemExit('STOP: renal row %s is not served' % r['id'])
    for k in r:
        if k not in sv:
            skipped[k] += 1
    diff = [k for k in r if k in sv and jd(r[k]) != jd(sv[k])]
    if not diff:
        continue
    ren_before[r['id']] = copy.deepcopy(sv)
    ren_ids.append(r['id'])
    for k in diff:
        sv[k] = r[k]
    field_counts.update(diff)
print('RENAL    %d of %d rows changed, by field: %s'
      % (len(ren_ids), len(N), dict(field_counts)))
print('         payload keys not on the served row, NOT written: %s' % dict(skipped))

# --- 3. the endocrine twenty, appended
E = json.load(open(a.append_, encoding='utf-8'))['items']
for r in E:
    if r['id'] in by:
        raise SystemExit('STOP: %s is already served; an append would duplicate it' % r['id'])
appended, dropped = [], collections.Counter()
for r in E:
    row = copy.deepcopy(r)
    for k in DROP_ON_APPEND:
        if k in row:
            dropped[k] += 1
            row.pop(k)
    items.append(row); by[row['id']] = row
    appended.append(row['id'])
print('APPEND   %d rows, ids %s .. %s | dropped before writing: %s'
      % (len(appended), appended[0], appended[-1], dict(dropped)))
print('         %d rows now served' % len(items))

# --- proofs
items_before = copy.deepcopy(items)
if 'window.__UGDATA=' + json.dumps(ORIG, separators=(',', ':'), ensure_ascii=False) != raw:
    raise SystemExit('STOP: the reversal does not reproduce the served chunk')
print('REVERSAL  restoring the served rows reproduces the chunk byte for byte: PASS')

moved = []
for rid, old_row in rep_before.items():
    new_row = by[rid]
    for k in old_row:
        if k != 'stem' and jd(old_row[k]) != jd(new_row[k]):
            moved.append('%s.%s' % (rid, k))
for rid, old_row in ren_before.items():
    new_row = by[rid]
    if set(old_row) != set(new_row):
        moved.append('%s key set' % rid)
print('  fields outside the declared change that moved: %d' % len(moved))
if moved:
    print('  %r' % moved[:8])
    raise SystemExit('STOP: the fold moved something it did not declare')

seg = lambda s: len([p for p in re.split(r'(?:^|\s)[A-E]:\s', str(s or '')) if p.strip()])
short = [x['id'] for x in items if seg(x.get('distractors')) < len(x.get('options') or [])]
print('  rows whose distractor segments are fewer than their options: %d of %d' % (len(short), len(items)))
if short:
    raise SystemExit('STOP: %d rows lack a distractor segment' % len(short))
bad = gained_or_lost(ORIG, items, allow_gained=ALLOW_GAINED)
print('  rows whose key set changed without a declaration: %d' % len(bad))
if bad:
    raise SystemExit('STOP: %r' % dict(list(bad.items())[:5]))

chunk = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
chunk_sha = hashlib.sha256(chunk.encode()).hexdigest()
name = 'step1-%s.js' % chunk_sha[:16]
cnt = collections.Counter(x.get('chapter') for x in items)
reg = {'generated_by': GEN, 'built_against': chunk_sha, 'items': len(items),
       'banks': {'ug': {'items': len(items),
                        'sections': [{'sec': 'ug', 'modules': [{'ch': k, 'count': v} for k, v in cnt.most_common()], 'total': len(items)}],
                        'packed_by': GEN}}}
regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
regname = 'registry-%s.js' % hashlib.sha256(regtext.encode()).hexdigest()[:16]
if reg['built_against'] != chunk_sha or chunk.count('option_notes') != 0:
    raise SystemExit('STOP: the registry would not describe this chunk, or option_notes came back')
print('BUILD    chunk %s (%d chars, sha %s), registry %s' % (name, len(chunk), chunk_sha[:16], regname))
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
bk = {x['id']: x for x in back}
print('READ BACK %d items | option_notes occurrences %d | rows %d'
      % (len(back), sum(1 for x in back if 'option_notes' in x), len(back)))
for r in reps:
    print('  %-12s stem %4d -> %4d | ask unchanged %s | answer %r'
          % (r['id'], len(rep_before[r['id']]['stem']), len(bk[r['id']]['stem']),
             bk[r['id']]['ask'] == rep_before[r['id']]['ask'], bk[r['id']]['answer']))
print('  ugA-338 opening: %r' % bk['ugA-338']['stem'][:120])
print('  ugA-338 ask    : %r' % bk['ugA-338']['ask'])
print('  defect phrase "cannot tell carboxyhaemoglobin from oxyhaemoglobin" present: %s'
      % ('cannot tell carboxyhaemoglobin from oxyhaemoglobin' in bk['ugA-338']['stem']))
print('  ugA-341 opening: %r' % bk['ugA-341']['stem'][:120])
print('  endocrine appended: %s' % ('s1-endo-9543' in bk))
