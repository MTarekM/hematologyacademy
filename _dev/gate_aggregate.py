#!/usr/bin/env python3
"""Aggregate the per-chapter gate logs into fail classes, with the instrument faults held apart."""
import glob, re, collections, json

CH = {}
for f in sorted(glob.glob('/tmp/gate_*.log')):
    slug = f.split('/gate_')[1][:-4]
    if slug in ('s2ck', 'eth', 'summary'):
        continue
    CH[slug] = f

tot_items = 0
cls = collections.Counter()
per_ch = {}
ratio_long = ratio_short = 0
for slug, f in sorted(CH.items()):
    txt = open(f, encoding='utf-8').read()
    m = re.search(r'screened before any check: options strings on (\d+) item', txt)
    n = int(m.group(1)) if m else 0
    tot_items += n
    c = collections.Counter()
    for line in txt.splitlines():
        mm = re.match(r'\s+FAIL (\S+): (.*)', line)
        if not mm:
            continue
        body = mm.group(2)
        if 'key/distractor length ratio' in body:
            c['length ratio'] += 1
            r = re.search(r'ratio ([\d.]+)', body)
            if r:
                v = float(r.group(1))
                if v > 1.40: ratio_long += 1
                else: ratio_short += 1
        elif 'length window' in body:
            c['length window'] += 1
        elif 'section name' in body:
            c['section name in source_page'] += 1
        elif 'margin' in body:
            c['key-length margin'] += 1
        else:
            c[body.split(':')[0][:44]] += 1
    per_ch[slug] = (n, c)
    cls.update(c)

print('chapters', len(CH), 'items', tot_items)
print('%-34s %6s %s' % ('chapter', 'items', 'fails by class'))
for slug, (n, c) in sorted(per_ch.items(), key=lambda x: -sum(x[1][1].values())):
    print('%-34s %6d %s' % (slug[:34], n, ', '.join('%s %d' % (k, v) for k, v in c.most_common())))
print()
print('TOTAL by class:', dict(cls.most_common()))
print('length ratio: key longer than band %d, key shorter than band %d' % (ratio_long, ratio_short))
print('total fail rows', sum(cls.values()))
