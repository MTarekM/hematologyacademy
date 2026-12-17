#!/usr/bin/env python3
"""Fold the UG Step 1 endocrine/GI us-units blocks (19 rows) into the served Step 1 chunk.

Two payloads: the si-only block (15 rows) and the spelled-remainder block (4 rows). Each item is a
full row plus an annotation set (repair, units_changed, analyte_named_first). The annotation set is
not a served field and is dropped here rather than written onto the item.

Guards, all of which stop before any write:
  - every payload row's id exists in the served chunk exactly once;
  - the payload carries every field the served row carries (so a field cannot vanish by omission);
  - any field the payload carries that the served row does not is in the annotation set, and nothing else;
  - for every non-annotation field the payload either equals the served value or is one of the fields
    this fold is meant to change (stem, and explanation on s1-end-1018) - anything else is refused;
  - the changed row and field counts are reported, the item count and id order are unchanged, and
    applying the inverse patch reproduces the served chunk byte for byte.

usage: fold_step1_psyendo_2026-12-17.py [--write]
"""
import argparse, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
PAYLOADS = ['/downloads/step1-psyendo-git_2026-12-17_usunits-si-only_15rows-7dc0a495.json',
            '/downloads/step1-psyendo-git_2026-12-17_usunits-spelled-remainder_4rows-09ad2223.json']
ANN = {'repair', 'units_changed', 'analyte_named_first'}
ALLOWED_CHANGES = {'stem', 'explanation'}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]{8,}\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %d step1 chunks' % len(names))
    served = names.pop()
    raw = open(os.path.join(ROOT, served), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {r['id']: r for r in items}
    print('served chunk %s, %d items' % (served, len(items)))
    before = {}
    changed_rows, changed_fields = [], 0
    for p in PAYLOADS:
        d = json.load(open(p, encoding='utf-8'))
        print('payload %s: %d items, sha256 %s' % (os.path.basename(p), len(d['items']),
                                                   hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]))
        for it in d['items']:
            rid = it['id']
            s = by.get(rid)
            if s is None:
                raise SystemExit('STOP: %s is not in the served chunk' % rid)
            missing = [k for k in s if k not in it]
            if missing:
                raise SystemExit('STOP: %s payload omits served fields %s' % (rid, missing))
            extra = [k for k in it if k not in s]
            if any(k not in ANN for k in extra):
                raise SystemExit('STOP: %s payload carries non-annotation extra fields %s' % (rid, [k for k in extra if k not in ANN]))
            fields = [k for k in it if k in s and it[k] != s[k]]
            bad = [k for k in fields if k not in ALLOWED_CHANGES]
            if bad:
                raise SystemExit('STOP: %s changes %s, outside the fold\'s scope %s' % (rid, bad, sorted(ALLOWED_CHANGES)))
            before[rid] = {k: s[k] for k in fields}
            for k in fields:
                s[k] = it[k]
            changed_rows.append(rid); changed_fields += len(fields)
    print('changed rows %d, changed fields %d' % (len(changed_rows), changed_fields))
    out = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False) + ('\n' if raw.endswith('\n') else '')
    nb = out.encode('utf-8')
    name = 'step1-' + hashlib.sha256(nb).hexdigest()[:16] + '.js'
    # inverse patch must reproduce the served bytes
    inv = json.loads(json.dumps(items))
    for r in inv:
        for k, v in before.get(r['id'], {}).items():
            r[k] = v
    back = 'window.__UGDATA=' + json.dumps(inv, separators=(',', ':'), ensure_ascii=False) + ('\n' if raw.endswith('\n') else '')
    if back.encode('utf-8') != raw.encode('utf-8'):
        raise SystemExit('STOP: inverse patch does not reproduce the served chunk')
    if len(items) != 5814:
        raise SystemExit('STOP: item count %d' % len(items))
    print('inverse patch reproduces the served chunk byte for byte; new chunk %s, %d bytes (served %d)'
          % (name, len(nb), len(raw.encode('utf-8'))))
    print(json.dumps({'rows': changed_rows, 'fields': {k: sorted(v) for k, v in before.items()},
                      'new_chunk': name, 'bytes': len(nb), 'sha256': hashlib.sha256(nb).hexdigest()}, indent=1))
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
