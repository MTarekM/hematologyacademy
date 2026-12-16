#!/usr/bin/env python3
"""Fold row payloads as a field diff: only fields the served row already has, and only where they differ.

A payload row is a whole row, so writing it whole would introduce payload bookkeeping and would write back
fields a later publish removed. This tool computes the difference per row instead, names every payload key it
does not write, and refuses if the reversal does not reproduce the served chunk byte for byte.

usage: fold_field_repairs_2026-12-16.py --payload F --expect-sha F=SHA ... --expect-bank-sha B [--write]
"""
import argparse, collections, copy, datetime, hashlib, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version
from served_bank_write import write_served_bank
from guard_new_keys import gained_or_lost

ROOT = '/downloads/z299'
GEN = 'dev/fold_field_repairs_2026-12-16.py'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def jd(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)

ap = argparse.ArgumentParser()
ap.add_argument('--payload', action='append', required=True)
ap.add_argument('--expect-sha', action='append', default=[])
ap.add_argument('--expect-bank-sha', required=True)
ap.add_argument('--expect-old-sha')
ap.add_argument('--only', help='comma-separated field names this fold may write; anything else in the payload is ignored')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

declared = {}
for pair in a.expect_sha:
    p, s = pair.rsplit('=', 1)
    declared[os.path.abspath(p)] = s
for p in a.payload:
    d = declared.get(os.path.abspath(p))
    if not d or len(d) < 16:
        raise SystemExit('REFUSING: no --expect-sha of at least 16 hex for %s' % os.path.basename(p))
    got = sha256(p)
    if not got.startswith(d):
        raise SystemExit('REFUSING: %s hashes to %s..., declared %s...' % (os.path.basename(p), got[:16], d[:16]))
    print('  sha OK  %-58s %s' % (os.path.basename(p), got[:16]))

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

if a.expect_old_sha:
    old_path = os.path.join(ROOT, 'step1-%s.js' % a.expect_old_sha[:16])
    if sha256(old_path) != a.expect_old_sha:
        raise SystemExit('STOP: the named base file is not the declared base')
    old = json.loads(open(old_path, encoding='utf-8').read()[len('window.__UGDATA='):])
    mism = [x['id'] for x, o in zip(items, old) if jd(x) != jd(o)]
    print('BASE  %s vs served: %d of %d rows identical, %d differ' % (os.path.basename(old_path), len(old) - len(mism), len(old), len(mism)))
    if mism:
        raise SystemExit('STOP: the payloads\' base is not the served chunk')

field_counts, changed, skipped, unknown = collections.Counter(), [], collections.Counter(), []
for p in a.payload:
    d = json.load(open(p, encoding='utf-8'))
    rows = d.get('items') or d.get('rows') or []
    print('  %s: %d row(s)' % (os.path.basename(p), len(rows)))
    for r in rows:
        sv = by.get(r['id'])
        if sv is None:
            unknown.append(r['id']); continue
        for k in r:
            if k not in sv:
                skipped[k] += 1
        allowed = set(a.only.split(',')) if a.only else None
        diff = [k for k in r if k in sv and jd(r[k]) != jd(sv[k]) and (allowed is None or k in allowed)]
        if not diff:
            continue
        changed.append((r['id'], diff))
        for k in diff:
            sv[k] = r[k]
        field_counts.update(diff)
if unknown:
    raise SystemExit('STOP: ids not served: %r' % unknown[:5])
print('FOLD     %d rows changed; by field: %s' % (len(changed), dict(field_counts)))
for rid, diff in changed:
    print('           %-14s %s' % (rid, ','.join(diff)))
print('         payload keys not on the served row, NOT written: %s' % dict(skipped))

if 'window.__UGDATA=' + json.dumps(ORIG, separators=(',', ':'), ensure_ascii=False) != raw:
    raise SystemExit('STOP: the reversal does not reproduce the served chunk')
print('REVERSAL  restoring the served rows reproduces the chunk byte for byte: PASS')
bad = gained_or_lost(ORIG, items)
print('  rows whose key set changed: %d' % len(bad))
if bad:
    raise SystemExit('STOP: %r' % dict(list(bad.items())[:5]))
seg = lambda s: len([x for x in re.split(r'(?:^|\s)[A-E]:\s', str(s or '')) if x.strip()])
short = [x['id'] for x in items if seg(x.get('distractors')) < len(x.get('options') or [])]
print('  rows whose distractor segments are fewer than their options: %d of %d' % (len(short), len(items)))
if short:
    raise SystemExit('STOP: %d rows lack a distractor segment' % len(short))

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
if chunk.count('option_notes') != 0:
    raise SystemExit('STOP: option_notes came back')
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
# served-bank.json: the one machine-readable line a lane reads instead of deriving a name. It carries BOTH
# served banks, read from the page's defer-loader and measured on disk in this run, so a lane can tell whether
# Step 2 CK moved as well as whether Step 1 did.
sb = write_served_bank(ROOT, nxt, ug_name=name, ug_sha=chunk_sha, ug_rows=len(items))
back = {x['id']: x for x in json.loads(open(os.path.join(ROOT, name), encoding='utf-8').read()[len('window.__UGDATA='):])}
for rid, diff in changed:
    print('  READ BACK %-14s %s' % (rid, {k: (str(back[rid][k])[:60]) for k in diff}))
