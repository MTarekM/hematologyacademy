#!/usr/bin/env python3
"""Step 1: block61, block62-v2, block63, the four burns own-words replacements, and s1-mul-1062's re-source.

block62 v2 (sha c062fcc5) supersedes the 80087f4f upload, which the lane trashed: only 4349 changed - its ask
now asks what the tracing means, its key states the meaning, and a long QT distractor replaces the pulmonary
embolism.

The burns four are the first own-words replacements: source_page and source_book REMOVED so no page is cited
and none invented, source carrying an "Ours." line, explanations rewritten. Their gate verdict is
PARTIAL-with-zero-fails and the record must say that, not PASSED.

usage: fold_step1_blocks_burns_2026-12-12.py [--write]
"""
import argparse, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
import ak_mint

ROOT = '/downloads/z299'
D = '/downloads'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
DERIVED = ('ak', 'ch', 'sec', 'n', 'grp', 'tag', 'step', 'chapter')

ADD = [
    ('s1-pat-block61-2026-12-12.json', None),
    ('s1-pat-block62-2026-12-12-v2-4349-revised.json', None),
    ('s1-pat-block63-2026-12-12.json', None),
]
REPL = [
    ('s1-mul-burns-ours-2026-12-12.json', '4d2da48b4c8a'),
    ('s1-corrections-mul-1062-repoint-haemonc-2026-12-12-37b3c351.json', '912e2d565ee908f8'),
]
# fields a payload may legitimately REMOVE
REMOVE_OK = ('source_page', 'source_book', 'page_pin')


def rows_of(path):
    d = json.load(open(path, encoding='utf-8'))
    if isinstance(d, list):
        return d
    return d.get('items') or d.get('rows') or ([d] if 'id' in d else [])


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

    for fn, sha8 in REPL:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if not got.startswith(sha8):
            raise SystemExit('STOP: %s sha %s does not start %s' % (fn, got[:16], sha8))
        for r in rows_of(p):
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: replacement %s is not served' % r['id'])
            n = 0
            for f, v in r.items():
                if f in DERIVED:
                    continue
                if v is None and f in REMOVE_OK and f in it:
                    del it[f]
                    n += 1
                    touched.setdefault(r['id'], set()).add(f)
                    print('     %-16s %-12s REMOVED' % (r['id'], f))
                    continue
                if it.get(f) != v:
                    n += 1
                    touched.setdefault(r['id'], set()).add(f)
                    print('     %-16s %-12s -> %s' % (r['id'], f, str(v)[:40]))
                    it[f] = v
            print('  %-16s %d field(s)' % (r['id'], n))

    new = []
    for fn, _ in ADD:
        p = os.path.join(D, fn)
        for r in rows_of(p):
            if r['id'] in by:
                raise SystemExit('STOP: addition %s is already served' % r['id'])
            if not r.get('chapter'):
                raise SystemExit('STOP: %s carries no chapter' % r['id'])
            r = dict(r)
            r['ch'] = r['chapter']
            new.append(r)
    new = ak_mint.stamp(new, taken=['aq' + str(x['id']) for x in items])
    out = items + new
    print('  added %d: %s' % (len(new), ', '.join(x['id'] for x in new)))

    bad = []
    for old, cur in zip(before, out):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(cur) if old.get(k) != cur.get(k)}
            if diff - touched[old['id']]:
                bad.append((old['id'], sorted(diff - touched[old['id']])))
        elif enc(old) != enc(cur):
            bad.append((old['id'], ['changed but never named']))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d of the %d pre-existing records touched, %d appended' % (len(touched), len(items), len(new)))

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
    print('  %s -> %s | %d -> %d | build %s -> %s' % (name, nm, len(items), len(out), build, nxt))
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
