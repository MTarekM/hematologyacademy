#!/usr/bin/env python3
"""Fold the 20 delivered label deltas into the served step1 chunk and publish it as a new file.

Each delta names an id, the field, a before value and an after value. A row is folded only if its
before value matches the served row byte for byte; anything else is refused rather than guessed.
The new chunk is content-addressed, the old one stays, and index.html names the new one in the same
commit.
"""
import hashlib, json, os, re, subprocess, sys

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
DELTAS = ['/downloads/step1-label-delta-applied-2026-12-14-91be4517.json',
          '/downloads/step1-label-delta-block-multisystem-never-delivered-2026-12-14-5c8b8497.json']


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '120', '-o', '/tmp/s1.bin', BASE + name], capture_output=True)
    return open('/tmp/s1.bin', 'rb').read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


idx = fetch('index.html').decode('utf-8', 'replace')
cur_name = [n for n in re.findall(r'src="\./(step1-[0-9a-f]+\.js)"', idx)][0]
raw = fetch(cur_name)
print('served step1', cur_name, len(raw), 'B sha256', sha(raw))
text = raw.decode('utf-8')
head = 'window.__UGDATA='
assert text.startswith(head)
rows = json.loads(text[text.index('['): text.rindex(']') + 1])
print('rows', len(rows), 'distinct ids', len({r['id'] for r in rows}))

by_id = {r['id']: r for r in rows}
applied, refused = [], []
for f in DELTAS:
    d = json.load(open(f))
    print('delta', os.path.basename(f), d.get('kind'), d.get('block'), 'served_sha256', (d.get('served_sha256') or '')[:16],
          'rows', len(d['rows']))
    for r in d['rows']:
        rid, field = r['id'], r.get('field', 'topic')
        row = by_id.get(rid)
        if row is None:
            refused.append((rid, 'id not in the served chunk'))
            continue
        if row.get(field) != r['before']:
            refused.append((rid, 'before does not match: served %r' % (row.get(field),)))
            continue
        row[field] = r['after']
        applied.append((rid, field, r['before'], r['after']))
print('applied', len(applied), 'refused', len(refused))
for x in refused:
    print('   REFUSED', x)

body = json.dumps(rows, separators=(',', ':'), ensure_ascii=False)
new_text = head + body + ';\n'
new_bytes = new_text.encode('utf-8')
name = 'step1-%s.js' % sha(new_bytes)[:16]
open(os.path.join(ROOT, name), 'wb').write(new_bytes)
print('new chunk', name, len(new_bytes), 'B sha256', sha(new_bytes))

back = json.loads(open(os.path.join(ROOT, name), encoding='utf-8').read()[len(head):].rstrip().rstrip(';'))
print('round-trip rows', len(back), 'ids', len({r['id'] for r in back}))
ok = sum(1 for a in applied if {r['id']: r for r in back}[a[0]][a[1]] == a[3])
print('after-values present verbatim in the new file:', ok, 'of', len(applied))
json.dump({'new_file': name, 'bytes': len(new_bytes), 'sha256': sha(new_bytes), 'old_file': cur_name,
           'old_sha256': sha(raw), 'applied': applied, 'refused': refused},
          open('/tmp/label-fold.json', 'w'), indent=1)
print('OLD_SHA', sha(raw))
print('NEW_SHA', sha(new_bytes))
