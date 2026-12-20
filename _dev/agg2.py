import glob, re, collections

CH = {}
for f in sorted(glob.glob('/tmp/gate_*.log')):
    slug = f.split('/gate_')[1][:-4]
    if slug in ('s2ck', 'summary'):
        continue
    CH[slug] = f

tot = 0
cls = collections.Counter()
long_ = short_ = 0
perch = {}
for slug, f in CH.items():
    txt = open(f, encoding='utf-8').read()
    m = re.search(r'options strings on (\d+) item', txt)
    n = int(m.group(1)) if m else 0
    tot += n
    c = collections.Counter()
    for line in txt.splitlines():
        mm = re.match(r'\s+FAIL (\S+): (.*)', line)
        if not mm:
            continue
        b = mm.group(2)
        if 'key/distractor length ratio' in b:
            c['length ratio'] += 1
            r = re.search(r'ratio ([\d.]+)', b)
            v = float(r.group(1)) if r else 0
            if v > 1.40:
                long_ += 1
            else:
                short_ += 1
        elif 'length window' in b:
            c['length window'] += 1
        elif 'section name' in b:
            c['section name in source_page'] += 1
        elif 'margin' in b:
            c['key-length margin'] += 1
        else:
            c['other'] += 1
    perch[slug] = (n, dict(c))
    cls.update(c)

print('chapters', len(CH), 'items', tot)
for slug, (n, c) in sorted(perch.items(), key=lambda kv: -sum(kv[1][1].values())):
    print('%-30s %5d  %s' % (slug[:30], n,
          ', '.join('%s %d' % (k, v) for k, v in sorted(c.items(), key=lambda x: -x[1])[:4])))
print()
print('TOTAL classes:', dict(cls.most_common(8)))
print('length ratio: key longer than band %d, key shorter %d' % (long_, short_))
print('total fail rows', sum(cls.values()))
