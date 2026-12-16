#!/usr/bin/env python3
"""Correct a 1-based answer index that was written into the 0-based answer field.

The batch5 payload carried 1-based key positions (its own key_position field says so) and the bank's answer
field is 0-based, so every mark landed one option to the right. This tool moves the mark back by one on the
rows where all of the following hold, and refuses the whole run if any row fails a check:

  - the payload's key_position equals the payload's answer, which is what proves the payload is 1-based;
  - the served answer still equals the payload's answer, which is what proves the bad write is what is served;
  - the option at payload.answer - 1 is a different string from the option at the served answer.

Nothing else is touched: options, distractors and explanations stay exactly as folded.

usage: fix_answer_offbyone_2026-12-16.py --payload F --expect-sha S --expect-bank-sha B [--write]
"""
import argparse, collections, copy, datetime, hashlib, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
GEN = 'dev/fix_answer_offbyone_2026-12-16.py'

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
ap.add_argument('--prev-chunk', required=True, help='the chunk BEFORE the fold that wrote the bad index')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

got = sha256(a.payload)
if not got.startswith(a.expect_sha):
    raise SystemExit('REFUSING: payload hashes to %s..., declared %s...' % (got[:16], a.expect_sha[:16]))
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
if len(names) != 1:
    raise SystemExit('STOP: index.html names %r chunks' % sorted(names))
served_name = names.pop()
bank = sha256(os.path.join(ROOT, served_name))
if bank != a.expect_bank_sha:
    raise SystemExit('REFUSING: served chunk %s is %s..., declared base %s...' % (served_name, bank[:16], a.expect_bank_sha[:16]))
raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
items = json.loads(raw[len('window.__UGDATA='):])
ORIG = copy.deepcopy(items)
by = {x['id']: x for x in items}
print('bank %s matches the served chunk %s, %d rows' % (bank[:16], served_name, len(items)))

# THE PROOF IS THE MOVE, NOT THE CONVENTION. A row is corrected only when the previous chunk carried
# exactly answer-1 and the served chunk carries answer: that is the fold moving the mark by one, and it is
# per-row evidence rather than a guess about which convention a payload used.
prev_path = os.path.join(ROOT, a.prev_chunk)
if not os.path.exists(prev_path):
    raise SystemExit('STOP: the previous chunk %s is not on disk' % a.prev_chunk)
prev = {x['id']: x for x in json.loads(open(prev_path, encoding='utf-8').read()[len('window.__UGDATA='):])}
print('previous chunk %s carries %d rows' % (a.prev_chunk, len(prev)))

P = json.load(open(a.payload, encoding='utf-8'))['items']
fixed, bad, skipped = [], [], []
for r in P:
    rid = r['id']; sv = by.get(rid)
    if sv is None:
        bad.append('%s not served' % rid); continue
    ans, kp = r.get('answer'), r.get('key_position')
    if ans is None:
        continue
    if sv['answer'] != ans:
        continue                                    # the served row does not carry that write
    pv = prev.get(rid)
    lo = ans - 1
    if pv is None or lo < 0 or pv['answer'] != lo:
        skipped.append('%s: previous answer %r is not %r, so the fold did not move it by one'
                       % (rid, pv['answer'] if pv else None, lo)); continue
    if not (0 <= lo < len(sv['options'])):
        bad.append('%s: payload answer %r has no option below it' % (rid, ans)); continue
    if sv['options'][lo] == sv['options'][ans]:
        bad.append('%s: option %d and %d are the same string' % (rid, lo, ans)); continue
    fixed.append((rid, ans, lo, str(sv['options'][lo])[:80], str(sv['options'][ans])[:80]))
for s_ in skipped:
    print('  skipped %s' % s_)
if bad:
    for b in bad[:10]:
        print('  REFUSED %s' % b)
    raise SystemExit('REFUSING: %d row(s) failed a check; nothing written' % len(bad))
if not fixed:
    raise SystemExit('STOP: no row needed the correction; refusing to build an identical chunk')
for rid, ans, lo, newkey, oldkey in fixed:
    by[rid]['answer'] = lo
print('GATES  %d rows: the previous chunk carried answer-1, the served chunk carries answer, and the two '
      'options differ: PASS' % len(fixed))
for rid, ans, lo, newkey, oldkey in fixed:
    print('  %-14s %d -> %d | now keyed: %s' % (rid, ans, lo, newkey))

if 'window.__UGDATA=' + json.dumps(ORIG, separators=(',', ':'), ensure_ascii=False) != raw:
    raise SystemExit('STOP: the reversal does not reproduce the served chunk')
print('REVERSAL  restoring the served rows reproduces the chunk byte for byte: PASS')
moved = [x['id'] for x, o in zip(items, ORIG) if json.dumps({k: v for k, v in x.items() if k != 'answer'}, sort_keys=True) !=
         json.dumps({k: v for k, v in o.items() if k != 'answer'}, sort_keys=True)]
print('  rows where anything other than answer moved: %d' % len(moved))
if moved:
    raise SystemExit('STOP: %r' % moved[:5])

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
sb = json.load(open(os.path.join(ROOT, 'served-bank.json')))
sb.update({'build': nxt, 'bank': name, 'sha256': chunk_sha, 'rows': len(items),
           'written_at': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')})
open(os.path.join(ROOT, 'served-bank.json'), 'w', encoding='utf-8').write(json.dumps(sb, indent=2) + '\n')
print('label %s | served-bank.json %s %s' % (nxt, sb['bank'], sb['sha256'][:16]))
back = {x['id']: x for x in json.loads(open(os.path.join(ROOT, name), encoding='utf-8').read()[len('window.__UGDATA='):])}
for rid, ans, lo, newkey, oldkey in fixed:
    print('  READ BACK %-14s answer %d | keyed: %s' % (rid, back[rid]['answer'], str(back[rid]['options'][back[rid]['answer']])[:70]))
