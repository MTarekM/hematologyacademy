#!/usr/bin/env python3
"""Repair the three defects the 10:06 publish left, plus the eight ch-less rows.

Every edit is stated as id, field, and the exact before text, and refused if the served text is not
that. The ch fill is the one structural change: an appended item that carries no ch is given
chapter, because in this bank ch and chapter are the same value and the baseline is ch == chapter
on every row.

Also derives version.json and build.json from the same build string that goes into index.html and
sw.js, and refuses the build when the three disagree - the check that was missing when z316 shipped
a page and a version file that named different builds.

usage: repair_step1_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
OLD_BUILD = 'z317'
NEW_BUILD = 'z318'
WRITE = '--write' in sys.argv

CH_FILL = ['s1-hem-2096', 's1-hem-2098', 's1-hem-2099', 's1-hem-2100',
           's1-hem-2114', 's1-hem-2115', 's1-hem-2116', 's1-hem-2232']

EDITS = [
    ('s1-hem-2114', 'explanation', 'labelled', 'labeled'),
    ('s1-imm-c37', 'options', 'per microlitre', 'per microliter'),
    ('s1-legacy-0158', 'distractors', 'A: salbutamol', 'A: Albuterol'),
]


def load(path):
    t = open(path, encoding='utf-8').read()
    return t, json.loads(t[t.index('['):t.rindex(']') + 1])


def main():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    served = names.pop()
    path = os.path.join(ROOT, served)
    raw, items = load(path)
    print('served chunk %s, %d items, %d bytes' % (served, len(items), os.path.getsize(path)))
    by = {x['id']: x for x in items}

    print('\nEDITS')
    for rid, field, before, after in EDITS:
        it = by[rid]
        v = it.get(field)
        if isinstance(v, list):
            hits = [i for i, s in enumerate(v) if before in s]
            print('  %-18s %-12s list, %d option(s) contain %r' % (rid, field, len(hits), before))
            if len(hits) != 1:
                raise SystemExit('REFUSING: %s %s matched %d options, not one' % (rid, field, len(hits)))
            i = hits[0]
            if v[i].count(before) != 1:
                raise SystemExit('REFUSING: %s %s[%d] holds %r %d times' % (rid, field, i, before, v[i].count(before)))
            v[i] = v[i].replace(before, after)
        else:
            n = (v or '').count(before)
            print('  %-18s %-12s str, %d occurrence(s) of %r' % (rid, field, n, before))
            if n != 1:
                raise SystemExit('REFUSING: %s %s holds %r %d times, not once' % (rid, field, before, n))
            it[field] = v.replace(before, after)

    print('\nch FILL')
    for rid in CH_FILL:
        it = by[rid]
        if 'ch' in it:
            raise SystemExit('REFUSING: %s already carries ch' % rid)
        it['ch'] = it['chapter']
        print('  %-18s ch = %r' % (rid, it['ch']))

    print('\nGATES')
    bad_ch = [x['id'] for x in items if x.get('ch') != x.get('chapter')]
    print('  rows whose ch differs from chapter: %d %s' % (len(bad_ch), bad_ch[:6]))
    print('  rows with no ch: %d' % sum(1 for x in items if 'ch' not in x))
    br = [(x['id'], k) for x in items for k in ('stem', 'ask', 'explanation') for w in ('labelled', 'microlitre') if w in (x.get(k) or '')]
    br += [(x['id'], 'options') for x in items if any('microlitre' in o or 'labelled' in o for o in (x.get('options') or []))]
    print('  remaining labelled/microlitre in the repaired fields: %s' % (br or 'none'))
    print('  items %d, ids unique %s' % (len(items), len({x['id'] for x in items}) == len(items)))

    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    counts = {}
    for x in items:
        counts[x.get('chapter')] = counts.get(x.get('chapter'), 0) + 1
    mods = [{'ch': k, 'count': v} for k, v in sorted(counts.items(), key=lambda kv: -kv[1])]
    reg = {'generated_by': 'dev/repair_step1_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/repair_step1_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    print('\nBUILD chunk %s, registry %s' % (name, regname))

    E = None
    if not WRITE:
        print('dry run: nothing written')
        return
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    html2 = html.replace('./' + served, './' + name)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    html2 = html2.replace('./' + oldreg[0], './' + regname)
    html2 = html2.replace('content="%s"' % OLD_BUILD, 'content="%s"' % NEW_BUILD)
    if name not in html2 or regname not in html2 or served in html2:
        raise SystemExit('REFUSING: index.html rewrite failed')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % OLD_BUILD, "const BUILD = '%s';" % NEW_BUILD)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    entry = re.search(r'ha-entry" content="\./([^"]+)"', html2).group(1)
    json.dump({'build': NEW_BUILD, 'entry': 'assets/' + entry, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': NEW_BUILD, 'at': at, 'entry': 'assets/' + entry}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))

    # the check that was missing
    html3 = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ver = json.load(open(os.path.join(ROOT, 'version.json')))
    sw3 = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    a = re.search(r'ha-build" content="([^"]+)"', html3).group(1)
    b = ver['build']
    c = re.search(r"const BUILD = '([^']+)'", sw3).group(1)
    print('version check: index.html %s, version.json %s, sw.js %s, agree %s' % (a, b, c, a == b == c))
    if not (a == b == c):
        raise SystemExit('REFUSING: the three build strings disagree')
    _, back = load(os.path.join(ROOT, name))
    print('read back: %d items, ch==chapter %s, 2114 labelled %s, imm-c37 microlitre %s, 0158 salbutamol %s'
          % (len(back), all(x.get('ch') == x.get('chapter') for x in back),
             'labelled' in [x for x in back if x['id'] == 's1-hem-2114'][0]['explanation'],
             any('microlitre' in o for o in [x for x in back if x['id'] == 's1-imm-c37'][0]['options']),
             'salbutamol' in [x for x in back if x['id'] == 's1-legacy-0158'][0]['distractors']))
    print('written %s (%d B), %s, index.html, sw.js, version.json, build.json' % (name, os.path.getsize(os.path.join(ROOT, name)), regname))


if __name__ == '__main__':
    main()
