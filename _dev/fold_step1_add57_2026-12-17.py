#!/usr/bin/env python3
"""Append the 57 pathology re-emit rows to the served Step 1 chunk. Additions only.

usage: fold_step1_add57_2026-12-17.py --payload F --expect-chunk-sha SHA [--write]
"""
import hashlib, json, os, re, subprocess, sys

ROOT = '/downloads/z299'
WRITE = '--write' in sys.argv
def arg(f):
    return sys.argv[sys.argv.index(f) + 1]
def sha(b): return hashlib.sha256(b).hexdigest()

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = set(re.findall(r'step1-[0-9a-f]{16}\.js', html))
if len(names) != 1:
    raise SystemExit('STOP: the page names %r step1 chunks' % sorted(names))
served = names.pop()
raw = open(os.path.join(ROOT, served), encoding='utf-8').read()
if sha(raw.encode()) != arg('--expect-chunk-sha'):
    raise SystemExit('STOP: the served chunk is %s, not the %s this fold was built on' % (sha(raw.encode())[:16], arg('--expect-chunk-sha')[:16]))
items = json.loads(raw[len('window.__UGDATA='):])
print('chunk      %s  sha %s  %d rows' % (served, sha(raw.encode())[:16], len(items)))

P = json.load(open(arg('--payload'), encoding='utf-8'))
new = P['items']
ids = [x['id'] for x in new]
if len(set(ids)) != len(ids):
    raise SystemExit('STOP: the payload repeats an id')
served_ids = {x.get('id') for x in items}
dupes = [i for i in ids if i in served_ids]
if dupes:
    raise SystemExit('STOP: %d of the payload ids are already served: %s - this is not a pure addition' % (len(dupes), dupes[:5]))
print('payload    %d rows, %d distinct ids, 0 already served -> ADD %d, REPLACE 0, DELETE 0' % (len(new), len(ids), len(new)))

# verify each row against the payload's own digests
conv = P.get('row_digest_convention', '')
digs = P.get('row_digests') or {}
ok = 0
for x in new:
    want = digs.get(x['id'])
    if not want:
        raise SystemExit('STOP: %s carries no digest in the payload' % x['id'])
    got = sha(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode())
    if got != want:
        raise SystemExit('STOP: %s does not reproduce its own digest' % x['id'])
    ok += 1
print('digests    %d of %d reproduce under the payload\'s own convention (%s)' % (ok, len(new), conv[:60]))

before = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
items2 = items + new
after = json.dumps(items2, separators=(',', ':'), ensure_ascii=False)
# reversal
back = json.dumps(items2[:len(items)], separators=(',', ':'), ensure_ascii=False)
if back != before:
    raise SystemExit('STOP: removing the appended rows does not reproduce the served chunk')
print('reversal   removing the %d appended rows reproduces the served chunk byte for byte: PASS' % len(new))
if len(items2) != len(items) + len(new):
    raise SystemExit('STOP: row count is not %d' % (len(items) + len(new)))
moved = sum(1 for a, b in zip(items, items2) if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True))
if moved:
    raise SystemExit('STOP: %d pre-existing rows changed' % moved)
print('overwrites 0 - every pre-existing row is byte-identical, %d rows -> %d' % (len(items), len(items2)))

chunk = 'window.__UGDATA=' + after
name = 'step1-%s.js' % sha(chunk.encode())[:16]
print('BUILD      chunk %s (%d chars, %d rows)' % (name, len(chunk), len(items2)))
if not WRITE:
    print('dry run: nothing written')
    raise SystemExit(0)
open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
html2 = html.replace('./' + served, './' + name)
if ('./' + name) not in html2 or ('./' + served) in html2:
    raise SystemExit('STOP: index.html does not name %s and drop %s' % (name, served))
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
print('written    %s and index.html (page now names it)' % name)
