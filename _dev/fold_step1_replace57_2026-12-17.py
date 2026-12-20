#!/usr/bin/env python3
"""Replace the 57 PAT-REMIT rows in the served Step 1 chunk, in place. Overwrites only.

WHY A SEPARATE WRITER: fold_step1_add57_2026-12-17.py refuses a payload whose ids are already served,
because it exists to append. This one exists for the opposite case - a repair payload over rows that
are live - and its whole job is the refusal the other one performs in reverse: every id in the payload
must ALREADY be served, the replacement set must be exactly the number the caller names, the row count
must not move, and every row the payload does not name must come out byte-identical.

usage: fold_step1_replace57_2026-12-17.py --payload F --expect-payload-sha SHA \
         --expect-chunk-sha SHA --expect-replacements N [--write]
"""
import copy, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
WRITE = '--write' in sys.argv


def arg(f):
    return sys.argv[sys.argv.index(f) + 1]


def sha(b):
    return hashlib.sha256(b).hexdigest()


html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = set(re.findall(r'step1-[0-9a-f]{16}\.js', html))
if len(names) != 1:
    raise SystemExit('STOP: the page names %r step1 chunks' % sorted(names))
served = names.pop()
raw = open(os.path.join(ROOT, served), encoding='utf-8').read()
if sha(raw.encode()) != arg('--expect-chunk-sha'):
    raise SystemExit('STOP: the served chunk is %s, not the %s this fold was built on'
                     % (sha(raw.encode())[:16], arg('--expect-chunk-sha')[:16]))
items = json.loads(raw[len('window.__UGDATA='):])
print('chunk      %s  sha %s  %d rows' % (served, sha(raw.encode())[:16], len(items)))

pay_path = arg('--payload')
pay_raw = open(pay_path, 'rb').read()
if sha(pay_raw) != arg('--expect-payload-sha'):
    raise SystemExit('STOP: the payload on disk is %s, not the %s named' % (sha(pay_raw)[:16], arg('--expect-payload-sha')[:16]))
P = json.loads(pay_raw)
new = P['items']
want_n = int(arg('--expect-replacements'))
print('payload    %s  %d B  sha %s  %d rows' % (os.path.basename(pay_path), len(pay_raw), sha(pay_raw)[:16], len(new)))

ids = [x['id'] for x in new]
if len(set(ids)) != len(ids):
    raise SystemExit('STOP: the payload repeats an id')
by_id = {x.get('id'): i for i, x in enumerate(items)}
missing = [i for i in ids if i not in by_id]
if missing:
    raise SystemExit('STOP: %d payload ids are NOT served: %s - this is not an overwrite fold' % (len(missing), missing[:5]))
if len(ids) != want_n:
    raise SystemExit('STOP: the replacement set is %d, the caller named %d' % (len(ids), want_n))
print('population %d rows, %d distinct ids, all served -> ADD 0, REPLACE %d, DELETE 0' % (len(new), len(set(ids)), len(ids)))

conv = 'sha256 over json.dumps(item, sort_keys=True, separators=(",", ":"), ensure_ascii=False)'
digs = P.get('row_digests') or {}
for x in new:
    want = digs.get(x['id'])
    if not want:
        raise SystemExit('STOP: %s carries no digest in the payload' % x['id'])
    got = sha(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode())
    if got != want:
        raise SystemExit('STOP: %s does not reproduce its own digest' % x['id'])
print('digests    %d of %d reproduce under the payload\'s own convention (%s)' % (len(new), len(new), conv[:64]))

# the before side, kept for the readback and for the reversal
# deepcopy, not a sort_keys round trip: the reversal guard compares BYTES, and re-serialising a row
# with its keys sorted produces a different string from the one the served chunk holds.
before_rows = {i: copy.deepcopy(items[by_id[i]]) for i in ids}
changes = []
for x in new:
    b = items[by_id[x['id']]]
    keys = sorted(set(b) | set(x))
    changed = [k for k in keys if b.get(k) != x.get(k)]
    changes.append({'id': x['id'], 'keys_changed': changed,
                    'answer_before': b.get('answer'), 'answer_after': x.get('answer'),
                    'option_notes_before': 'option_notes' in b, 'option_notes_after': 'option_notes' in x})
    if not changed:
        raise SystemExit('STOP: %s is identical to the served row - that is a no-op, not a repair' % x['id'])
print('changed    every one of the %d rows differs from the served row' % len(new))
for c in changes:
    if 'option_notes' in c['keys_changed'] and c['option_notes_after']:
        raise SystemExit('STOP: %s would still carry option_notes' % c['id'])

items2 = list(items)
for x in new:
    items2[by_id[x['id']]] = x
if len(items2) != len(items):
    raise SystemExit('STOP: the row count moved')
touched = sum(1 for a, b in zip(items, items2) if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True))
if touched != len(new):
    raise SystemExit('STOP: %d rows differ from the served chunk, not %d' % (touched, len(new)))
print('guards     row count %d -> %d (unchanged); %d rows differ, all of them named; the other %d byte-identical'
      % (len(items), len(items2), touched, len(items) - touched))

# reversal: putting the served rows back must reproduce the served chunk byte for byte
back = list(items2)
for i in ids:
    back[by_id[i]] = before_rows[i]
if json.dumps(back, separators=(',', ':'), ensure_ascii=False) != json.dumps(items, separators=(',', ':'), ensure_ascii=False):
    raise SystemExit('STOP: restoring the served rows does not reproduce the served chunk')
print('reversal   restoring the %d served rows reproduces the served chunk byte for byte: PASS' % len(ids))

after = json.dumps(items2, separators=(',', ':'), ensure_ascii=False)
chunk = 'window.__UGDATA=' + after
name = 'step1-%s.js' % sha(chunk.encode())[:16]
new_bytes = len(chunk.encode())
print('BUILD      chunk %s (%d B, %d rows)' % (name, new_bytes, len(items2)))

# the loader comment: the two bank chunks' byte total, measured, not typed
sd = re.search(r'(s2data-[a-z0-9]+\.js)', html)
if not sd:
    raise SystemExit('STOP: index.html names no s2data chunk')
s2_bytes = os.path.getsize(os.path.join(ROOT, sd.group(1)))
total = new_bytes + s2_bytes
old_total = re.search(r'([\d]{2},[\d]{3},[\d]{3}) B cannot compete', html)
if not old_total:
    raise SystemExit('STOP: the loader comment does not carry the figure this fold corrects')
print('loader     comment says %s B; measured %d (step1) + %d (s2data) = %s B'
      % (old_total.group(1), new_bytes, s2_bytes, format(total, ',')))

if not WRITE:
    print('dry run: nothing written')
    raise SystemExit(0)

open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
html2 = html.replace('./' + served, './' + name)
if ('./' + name) not in html2 or ('./' + served) in html2:
    raise SystemExit('STOP: index.html does not name %s and drop %s' % (name, served))
html2 = html2.replace(old_total.group(1), format(total, ','))
if format(total, ',') not in html2:
    raise SystemExit('STOP: the loader comment was not corrected')
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
print('written    %s and index.html (chunk named, loader comment %s -> %s)' % (name, old_total.group(1), format(total, ',')))
json.dump({'changes': changes, 'chunk': name, 'chunk_bytes': new_bytes, 'loader_total': total},
          open('/tmp/replace57_readback.json', 'w'), indent=1)
print('readback   /tmp/replace57_readback.json')
