"""The nine new Step 2 CK aks against every ak the pack holds, and against the Step 1 chunk.

Two different failures to separate: a value already in use (identity reused - the lookup
resolves to the wrong row) and a value used twice among the nine (duplicate key).
"""
import gzip
import json
import os
import re

NINE = {
    's2ck-ren-61': 'q78f4e5a4a', 's2ck-ren-62': 'q6f4ed595d', 's2ck-ren-63': 'q33bcfbdbc',
    's2ck-ren-64': 'q2d5051dad', 's2ck-ren-65': 'q7ccf03f13', 's2ck-ren-66': 'q0878a8d7e',
    's2ck-ren-67': 'qde1fb9273', 's2ck-ren-68': 'q88e21215a', 's2ck-ren-69': 'q9ee5f1485',
}

pack = json.loads(gzip.decompress(open('/tmp/ug-pack-plain.bin', 'rb').read()))
pack_ak = {}
for r in pack:
    pack_ak.setdefault(str(r.get('ak') or ''), []).append(r.get('id'))
print('pack rows %d, distinct ak %d' % (len(pack), len(pack_ak)))

shape = re.compile(r'^[qa][a-z0-9]{6,15}$')
print('\nshape check (7-16 chars of [a-z0-9] beginning q or a):')
for i, a in NINE.items():
    print('  %-12s %-12s shape ok: %s' % (i, a, bool(shape.match(a))))

print('\ncollision against the pack:')
bad = 0
for i, a in NINE.items():
    if a in pack_ak:
        print('  COLLISION %s ak %s already used by %s' % (i, a, pack_ak[a]))
        bad += 1
print('  %d of 9 collide with the pack' % bad)

print('\nduplicate among the nine: %d distinct of 9' % len(set(NINE.values())))

step1 = '/tmp/s1.js'
if os.path.exists(step1):
    raw = open(step1, encoding='utf-8', errors='surrogateescape').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    s1_ak = {str(x.get('ak') or '') for x in items}
    print('\nstep 1 chunk: %d items, %d distinct ak' % (len(items), len(s1_ak)))
    hits = [(i, a) for i, a in NINE.items() if a in s1_ak]
    print('  of the nine, %d appear in the Step 1 chunk ak set: %s' % (len(hits), hits))
else:
    print('\nstep 1 chunk not on disk; skipped')
