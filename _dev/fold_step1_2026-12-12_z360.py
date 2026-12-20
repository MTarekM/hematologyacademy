#!/usr/bin/env python3
"""Step 1 half of the consolidated fold: two additions (s1-mic-9718, s1-mic-9719) and two
replacements (s1-mol-40, s1-pat-1261 v2). The ids are 9718/9719 because 1304 and 1305 were ALREADY
TAKEN by unrelated items - an id in a payload is not free because it looks sequential.

Additions are appended with ak = "aq"+id and ch derived from chapter, as every append now is.
Replacements are field-level: only a field whose value differs is written, so a payload that
omits a field cannot delete it. Containment is proven at the end.

usage: fold_step1_2026-12-12_z358.py [--write]
"""
import argparse, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
import ak_mint

ROOT = '/downloads/z299'
D = '/downloads'
ADD = ['s1-mic-9718-new-item-2026-12-12-f335e904.json', 's1-mic-9719-new-item-2026-12-12-e4984355.json']
REPL = ['mol-rewrite-12of48-f-2026-12-12-f0dfe01b.json', 's1-pat-1261-resource-and-explanation-patch-2026-12-12-v2-67fce4f4.json']
DERIVED = ('ak', 'ch', 'sec', 'n', 'grp', 'tag', 'step', 'chapter')
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def rows_of(p):
    d = json.load(open(p, encoding='utf-8'))
    return d if isinstance(d, list) else (d.get('items') or d.get('rows'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, name), encoding='utf-8').read()
    body = raw[raw.index('['):raw.rindex(']') + 1]
    items = json.loads(body)
    before = json.loads(body)
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d items' % (name, len(items)))
    touched = {}

    for fn in REPL:
        p = os.path.join(D, fn)
        if not os.path.exists(p):
            continue
        print('  %s' % fn)
        for r in rows_of(p):
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: replacement id %s is not served' % r['id'])
            n = 0
            for f, v in r.items():
                if f in DERIVED:
                    continue
                if it.get(f) != v:
                    n += 1
                    touched.setdefault(r['id'], set()).add(f)
                    print('     %-14s %-12s %s -> %s' % (r['id'], f, str(it.get(f))[:38].replace('\n', ' '), str(v)[:38].replace('\n', ' ')))
                    it[f] = v
            if n == 0:
                print('     %-14s nothing differs; the served row already carries the payload' % r['id'])

    new = []
    for fn in ADD:
        p = os.path.join(D, fn)
        for r in rows_of(p):
            if r['id'] in by:
                raise SystemExit('STOP: addition %s is already served' % r['id'])
            if not r.get('chapter'):
                raise SystemExit('STOP: %s carries no chapter to derive ch from' % r['id'])
            r = dict(r)
            r['ch'] = r['chapter']
            new.append(r)
    new = ak_mint.stamp(new, taken=['aq' + str(x['id']) for x in items])
    out = items + new
    print('  added %d, replaced fields on %d rows' % (len(new), len([k for k in touched if k not in {x['id'] for x in new}])))

    bad = []
    for old, cur in zip(before, out):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(cur) if old.get(k) != cur.get(k)}
            if diff - touched[old['id']]:
                bad.append((old['id'], sorted(diff - touched[old['id']])))
        elif enc(old) != enc(cur):
            bad.append((old['id'], ['changed but never named']))
    print('  containment: %d of %d records touched; every other record byte-identical' % (len(touched), len(items)))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])

    chunk = 'window.__UGDATA=' + enc(out)
    nm = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('./' + name, './' + nm).replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(nm) != 1 or name in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('  %s -> %s | %d -> %d items | build %s -> %s' % (name, nm, len(items), len(out), build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, nm), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s' % nm)
    return 0


if __name__ == '__main__':
    sys.exit(main())
