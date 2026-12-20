#!/usr/bin/env python3
"""Fold the RHEUM-RECITE block (4 rows) into the served Step 1 chunk, with a widened, recorded scope.

APPROVED ONE-OFF WIDENING, and why it is written here rather than assumed: the four edits are
gate-printed item fails on the same rows, and the gate of record will not pass a citation-only block
that carries them - a repairs-only block with no page fields reports an instrument fault on the
section-name check, and a citation-only block reports exactly the four defects. The instrument cannot
separate the two operations on these four rows, so the block arrives combined and the scope is
widened for this payload only. The rule stays as it is for everything else.

Allowed changes: stem, explanation, options, source.
Allowed additive fields (not served, written by this payload): source_page, source_book, source_second.
Still refused: any change to answer, ak, n, ch, chapter, topic, tag, grp, fa*, distractors; any
option added, removed or reordered; any changed option that is the keyed option.

usage: fold_step1_rheum_2026-12-17.py [--write]
"""
import argparse, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
PAYLOAD = '/downloads/step1-rheum-RECITE-pin0cdfb2ce-v1-2026-12-17-bf2363f4.json'
ALLOWED = {'stem', 'explanation', 'options', 'source'}
ADDITIVE = {'source_page', 'source_book', 'source_second'}
FORBIDDEN = {'answer', 'answer_index', 'answer_letter', 'ak', 'n', 'ch', 'chapter', 'topic', 'tag', 'grp', 'distractors'}

def digest(row):
    return 'sha256:' + hashlib.sha256(json.dumps(row, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]{8,}\.js', html))
    served = None
    for n in names:
        if os.path.exists(os.path.join(ROOT, n)) and n != 'step1-subtopics-4dab3bd0.js':
            loader = re.search(r'var files = \["\./(step1-[0-9a-f]+\.js)"', html)
            if loader and loader.group(1) == n:
                served = n
    if not served:
        raise SystemExit('STOP: cannot resolve the Step 1 chunk the loader names')
    raw = open(os.path.join(ROOT, served), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {r['id']: r for r in items}
    print('served chunk %s, %d items' % (served, len(items)))
    d = json.load(open(PAYLOAD, encoding='utf-8'))
    print('payload %s, sha256 %s, %d items'
          % (os.path.basename(PAYLOAD), hashlib.sha256(open(PAYLOAD, 'rb').read()).hexdigest()[:16], len(d['items'])))
    print('APPROVED SCOPE (one-off): changes %s; additive fields %s' % (sorted(ALLOWED), sorted(ADDITIVE)))
    before, verdict = {}, {}
    for it in d['items']:
        rid = it['id']; s = by.get(rid)
        if s is None:
            raise SystemExit('STOP: %s is not in the served chunk' % rid)
        missing = [k for k in s if k not in it]
        if missing:
            raise SystemExit('STOP: %s payload omits served fields %s' % (rid, missing))
        extra = [k for k in it if k not in s]
        if any(k not in ADDITIVE for k in extra):
            raise SystemExit('STOP: %s carries fields outside the approved additive set: %s' % (rid, [k for k in extra if k not in ADDITIVE]))
        changed = [k for k in it if k in s and it[k] != s[k]]
        bad = [k for k in changed if k not in ALLOWED]
        if bad:
            raise SystemExit('STOP: %s changes %s, outside the approved change set' % (rid, bad))
        for k in changed:
            if k in FORBIDDEN:
                raise SystemExit('STOP: %s changes a forbidden field %r' % (rid, k))
        if 'options' in changed:
            old, new = s['options'], it['options']
            if len(old) != len(new):
                raise SystemExit('STOP: %s option count %d -> %d' % (rid, len(old), len(new)))
            idx = [i for i, (x, y) in enumerate(zip(old, new)) if x != y]
            key = (s['answer'] - 1) if isinstance(s.get('answer'), int) else None
            if key is not None and key in idx:
                raise SystemExit('STOP: %s changes the keyed option (index %d)' % (rid, key))
            verdict.setdefault(rid, {})['option_indices_changed'] = idx
            verdict[rid]['keyed_index'] = key
        want = d['digests']['per_row'][rid]
        if digest(it) != want:
            raise SystemExit('STOP: %s payload digest does not reproduce' % rid)
        before[rid] = {k: s[k] for k in changed}
        for k in changed:
            s[k] = it[k]
        for k in extra:
            s[k] = it[k]
        verdict.setdefault(rid, {})['changed'] = sorted(changed)
        verdict[rid]['added'] = sorted(extra)
    print('per-row digests reproduce for all %d rows' % len(d['items']))
    for rid, v in verdict.items():
        print('  %-12s changed %s | added %s%s'
              % (rid, v['changed'], v['added'],
                 (' | option indices %s, keyed %s' % (v['option_indices_changed'], v['keyed_index'])) if 'option_indices_changed' in v else ''))
    out = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False) + ('\n' if raw.endswith('\n') else '')
    nb = out.encode('utf-8')
    name = 'step1-' + hashlib.sha256(nb).hexdigest()[:16] + '.js'
    inv = json.loads(json.dumps(items))
    for r in inv:
        if r['id'] in before:
            for k, v in before[r['id']].items():
                r[k] = v
            for k in verdict[r['id']]['added']:
                r.pop(k, None)
    back = 'window.__UGDATA=' + json.dumps(inv, separators=(',', ':'), ensure_ascii=False) + ('\n' if raw.endswith('\n') else '')
    if back.encode('utf-8') != raw.encode('utf-8'):
        raise SystemExit('STOP: inverse patch does not reproduce the served chunk')
    if len(items) != 5814:
        raise SystemExit('STOP: item count %d' % len(items))
    print('inverse patch reproduces the served chunk byte for byte; new chunk %s, %d bytes (served %d)'
          % (name, len(nb), len(raw.encode('utf-8'))))
    if a.write:
        p = os.path.join(ROOT, name)
        if os.path.exists(p):
            raise SystemExit('STOP: %s exists' % name)
        open(p, 'wb').write(nb)
        print('wrote', p)
    else:
        print('dry run; nothing written')

if __name__ == '__main__':
    main()
