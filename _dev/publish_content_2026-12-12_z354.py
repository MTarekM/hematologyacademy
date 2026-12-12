#!/usr/bin/env python3
"""One content publish, two chunks: Step 1 (two addenda, the seven nulls, s1-heme-039) and
Step 2 CK (three items, seven rows).

Every change is applied to a named field of a named row and guarded on the served value it was cut
against. A row is never replaced whole, so no field can be lost. Containment is proven per chunk:
every record the publish does not name re-serialises byte-identical to the served chunk.

usage: publish_content_2026-12-12_z354.py [--write]
"""
import argparse, hashlib, json, os, re, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build

ROOT = '/downloads/z299'
D = '/downloads'
NULLS = ['s1-eth-12', 's1-ren-1174', 's1-imm-c700029', 's1-imm-c700033',
         's1-imm-c700142', 's1-imm-c700163', 's1-hem-1007']
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def load_chunk(name):
    raw = open(os.path.join(ROOT, name), encoding='utf-8').read()
    body = raw[raw.index('['):raw.rindex(']') + 1]
    return raw, body, json.loads(body)


def contain(before, after, touched, label):
    bad = []
    for old, new in zip(before, after):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
            if diff - touched[old['id']]:
                bad.append((old['id'], sorted(diff - touched[old['id']])))
        elif enc(old) != enc(new):
            bad.append((old['id'], ['changed but never named']))
    print('  %-8s %d of %d records touched; every other record byte-identical' % (label, len(touched), len(before)))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    s1_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    s2_name = set(re.findall(r's2data-[0-9a-f]+\.js', html)).pop()

    # ---------------- Step 1 -------------------------------------------------------------
    raw1, body1, items1 = load_chunk(s1_name)
    before1 = json.loads(body1)
    by1 = {x['id']: x for x in items1}
    t1 = {}
    print('step1 %s, %d items' % (s1_name, len(items1)))
    for label, fn in [('spelling', 'spelling-addendum-2026-12-12-af270ac0.json'),
                      ('roles', 'role-addendum-2026-12-12-118f8715.json')]:
        p = json.load(open(os.path.join(D, fn), encoding='utf-8'))
        n = 0
        for o in p['ops']:
            it = by1[o['id']]
            oi = o.get('option_index')
            if oi not in (None, ''):
                i = int(oi)
                cur = it['options'][i]
                if o['from'] not in cur:
                    raise SystemExit('STOP: %s options[%d] does not hold %r' % (o['id'], i, o['from']))
                it['options'][i] = cur.replace(o['from'], o['to'])
                t1.setdefault(o['id'], set()).add('options'); n += 1
                continue
            f = o['field']
            cur = str(it.get(f) or '')
            if o['from'] not in cur:
                raise SystemExit('STOP: %s %s does not hold %r' % (o['id'], f, o['from']))
            it[f] = cur.replace(o['from'], o['to'])
            t1.setdefault(o['id'], set()).add(f); n += 1
        print('  %-8s %d ops applied' % (label, n))

    for i in NULLS:
        it = by1[i]
        print('  null     %-18s step %r -> "1"' % (i, it.get('step')))
        if it.get('step') is not None:
            raise SystemExit('STOP: %s step is %r, not null' % (i, it.get('step')))
        it['step'] = '1'
        t1.setdefault(i, set()).add('step')

    hp = json.load(open(os.path.join(D, 's1-heme-039-fix-2026-12-12-6acbbb73.json'), encoding='utf-8'))
    row = hp[0]
    it = by1[row['id']]
    print('  heme-039 key BEFORE: %r' % (it['options'][it['answer']]))
    for f in sorted(set(row) | set(it)):
        if f in ('ak', 'ch', 'sec', 'n', 'grp', 'tag', 'step', 'chapter'):
            continue          # derived fields stay as served
        if f in row and row[f] != it.get(f):
            print('  heme-039 %s: %d -> %d chars' % (f, len(str(it.get(f) or '')), len(str(row[f]))))
            it[f] = row[f]
            t1.setdefault(row['id'], set()).add(f)
    print('  heme-039 key AFTER : %r' % (it['options'][it['answer']]))
    contain(before1, items1, t1, 'step1')

    # ---------------- Step 2 CK ----------------------------------------------------------
    raw2, body2, items2 = load_chunk(s2_name)
    before2 = json.loads(body2)
    by2 = {x['id']: x for x in items2}
    t2 = {}
    print('s2data %s, %d items' % (s2_name, len(items2)))
    sp = json.load(open(os.path.join(D, 's2ck-fold-3items-7rows-2026-12-12-ebf4aac6.json'), encoding='utf-8'))
    for r in sp['rows']:
        it = by2[r['id']]
        f = r['field']
        if str(it.get(f) or '') != str(r['before'] or ''):
            raise SystemExit('STOP: %s %s is not the before text this row was cut against' % (r['id'], f))
        it[f] = r['after']
        t2.setdefault(r['id'], set()).add(f)
        print('  %-13s %-13s %s -> %s chars' % (r['id'], f, len(str(r['before'] or '')), len(str(r['after'] or ''))))
    for i in ('s2ck-psy-71', 's2ck-cv-224', 's2ck-cv-268'):
        print('  %-13s NBK542171 anywhere: %s | ak %s' % (i, 'NBK542171' in json.dumps(by2[i], ensure_ascii=False), by2[i].get('ak')))
    print('  cv-268 page fields: pdf_page %r source %r source_second %r'
          % (by2['s2ck-cv-268'].get('pdf_page'), by2['s2ck-cv-268'].get('source'), by2['s2ck-cv-268'].get('source_second')))
    contain(before2, items2, t2, 's2data')

    # ---------------- mint ---------------------------------------------------------------
    c1 = 'window.__UGDATA=' + enc(items1)
    n1 = 'step1-%s.js' % hashlib.md5(c1.encode()).hexdigest()[:8]
    c2 = 'window.__S2DATA=' + enc(items2)
    n2 = 's2data-%s.js' % hashlib.md5(c2.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('./' + s1_name, './' + n1).replace('./' + s2_name, './' + n2)
    html2 = html2.replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(n1) != 1 or html2.count(n2) != 1 or s1_name in html2 or s2_name in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('mint %s -> %s | %s -> %s | build %s -> %s' % (s1_name, n1, s2_name, n2, build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, n1), 'w', encoding='utf-8').write(c1)
    open(os.path.join(ROOT, n2), 'w', encoding='utf-8').write(c2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s, %s, index.html, sw.js, version.json' % (n1, n2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
