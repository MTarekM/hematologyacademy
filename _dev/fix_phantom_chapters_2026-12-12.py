#!/usr/bin/env python3
"""Fold three phantom chapter names onto the real ones. usage: [--write]"""
import hashlib, json, os, sys
from collections import Counter

ROOT = '/downloads/z299'
OLD_STEP1 = 'step1-b2928fbf.js'
OLD_REG = 'registry-af6eff47.js'
MAP = {'Endocrinology': 'Endocrine',
       'Antimicrobial Pharmacology': 'Pharmacology',
       'Metabolic and nutritional disorders': 'Biochemistry, Metabolism and Nutrition'}
WRITE = '--write' in sys.argv
md5 = lambda b: hashlib.md5(b).hexdigest()


def main():
    s = open(os.path.join(ROOT, OLD_STEP1), encoding='utf-8').read()
    i, j = s.index('['), s.rindex(']') + 1
    raw, tail = s[i:j], s[j:]
    D = json.loads(raw)
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    if enc(D) != raw:
        raise SystemExit('STOP: the serialiser does not reproduce the served step1 data')
    n = len(D)
    touched = [x['id'] for x in D if x.get('ch') in MAP or x.get('chapter') in MAP]
    before = len(Counter(x['ch'] for x in D))
    for x in D:
        for f in ('ch', 'chapter'):
            if x.get(f) in MAP:
                x[f] = MAP[x[f]]
    after = len(Counter(x['ch'] for x in D))
    print('items         %d -> %d | rows remapped %d | chapter names %d -> %d' % (n, len(D), len(touched), before, after))
    if len(D) != n:
        raise SystemExit('STOP: the item count moved')
    # containment: undo the remap on exactly the touched rows
    for x in D:
        if x['id'] in touched:
            for f in ('ch', 'chapter'):
                for a, b in MAP.items():
                    if x.get(f) == b:
                        x[f] = a
    if 'window.__UGDATA=' + enc(D) + tail != s:
        raise SystemExit('STOP: undoing the remap does not reproduce the served step1 file')
    print('guard         undoing the remap reproduces the served step1 file byte for byte')
    for x in D:
        if x['id'] in touched:
            for f in ('ch', 'chapter'):
                if x.get(f) in MAP:
                    x[f] = MAP[x[f]]
    new = 'window.__UGDATA=' + enc(D) + tail

    step1_name = 'step1-%s.js' % md5(new.encode())[:8]
    reg = json.loads(open(os.path.join(ROOT, OLD_REG), encoding='utf-8').read().split('=', 1)[1])
    c = Counter(x['ch'] for x in D)
    reg['generated_by'] = 'dev/fix_phantom_chapters_2026-12-12.py'
    reg['items'] = len(D)
    b = reg['banks']['ug']
    b['bank'] = step1_name; b['items'] = len(D)
    b['packed_by'] = 'dev/fix_phantom_chapters_2026-12-12.py'
    b['sections'][0]['modules'] = [{'ch': k, 'count': v} for k, v in c.most_common()]
    b['sections'][0]['total'] = len(D)
    regtxt = 'window.__REGISTRY=' + json.dumps(reg, ensure_ascii=False, separators=(',', ':'))
    reg_name = 'registry-%s.js' % md5(regtxt.encode())[:8]
    print('registry      %d modules, total %d | %s -> %s' % (len(b['sections'][0]['modules']), b['sections'][0]['total'], OLD_REG, reg_name))
    print('step1         %d -> %d B | %s -> %s' % (len(s), len(new), OLD_STEP1, step1_name))
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    idx2 = idx.replace(OLD_REG, reg_name).replace(OLD_STEP1, step1_name)
    if reg_name not in idx2 or step1_name not in idx2 or OLD_REG in idx2 or OLD_STEP1 in idx2:
        raise SystemExit('STOP: index.html rewrite failed')
    print('index.html    names %s and %s' % (reg_name, step1_name))
    if not WRITE:
        print('DRY RUN'); return
    open(os.path.join(ROOT, step1_name), 'w', encoding='utf-8').write(new)
    open(os.path.join(ROOT, reg_name), 'w', encoding='utf-8').write(regtxt)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    print('written       %s, %s, index.html' % (step1_name, reg_name))


if __name__ == '__main__':
    main()
