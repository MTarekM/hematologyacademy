#!/usr/bin/env python3
"""The endocrine/GI fold run: 11 additions and 1 replacement.

s1-git-3137 through 3146 are ALREADY SERVED, so the lane's new-ids list is ten short of what it claims:
those payloads are re-cuts of rows already in the bank. Checked by id against the served chunk before
anything was written, which is why they are not folded again.

Each payload is verified against the sha the lane declared before anything is written. Additions get
ak = aq+id and ch from chapter; the one replacement is field-level, so a payload that omits a field cannot
delete it.

usage: fold_psyendo_16_2026-12-12.py [--write]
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
    ('step1-psyendo-git_2026-12-12_2items_s1-endo-3093-3094.json', '43c75d4ca955826c32ea3cc99c5dd712d03d565c814f132bb40367629736f52e'),
    ('step1-psyendo-git_2026-12-12_2items_s1-endo-3095-3096.json', 'c03c62bc42d797a7ca37081400377c34be4647ccbc82e792ff4b566440836a62'),
    ('step1-psyendo-git_2026-12-12_2items_s1-endo-3097-3098.json', '5cc2f544915db4f185c4f84f178a48a942cb37d2d87576d37076a76f8e97d4da'),
    ('step1-psyendo-git_2026-12-12_1item_s1-endo-3100.json', 'd0933892bf4d45bec28f13414c1a9d6b5e9d9cfc66aaa8c61f3b9ab4d6cf6d56'),
    ('step1-psyendo-git_2026-12-12_2items_s1-endo-3101-3102.json', '5501c21aedf1a1492184567a2ad140130da5ff778bbc60572aea4027cb8a1612'),
    ('step1-psyendo-git_2026-12-12_1item_s1-endo-3103.json', 'fe0a66a88c4b96ac7b46ca466afe0f14b5de3c8d381106c54b507a21540db687'),
    ('step1-psyendo-git_2026-12-12_1item_s1-endo-3104.json', '4637777e9b749f35f3826bc95aecbcfee8ac483df6a2995f727cd49b1bf9dbd2'),
]
REPL = [
    ('step1-psyendo-git_2026-12-12_1item_s1-git-3099-frame-rewrite (1).json', '1321e3b7974e6271836592bc738f3311a705237b1d92ec5b04e70913bf8896e9'),
]


def rows_of(path):
    d = json.load(open(path, encoding='utf-8'))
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

    for fn, want in REPL:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the declared %s' % (fn, got[:16], want[:16]))
        for r in rows_of(p):
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: replacement %s is not served' % r['id'])
            n = 0
            for f, v in r.items():
                if f in DERIVED:
                    continue
                if it.get(f) != v:
                    n += 1
                    touched.setdefault(r['id'], set()).add(f)
                    print('     %-16s %-12s -> %s' % (r['id'], f, str(v)[:44]))
                    it[f] = v
            print('  %-16s %d field(s) replaced' % (r['id'], n))

    new = []
    for fn, want in ADD:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the declared %s' % (fn, got[:16], want[:16]))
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
    print('  added %d, replaced fields on %d row(s)' % (len(new), len(touched)))
    print('  ids added: %s' % ', '.join(x['id'] for x in new))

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
    print('  containment: %d of the %d pre-existing records touched, %d appended; every other record byte-identical'
          % (len(touched), len(items), len(new)))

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
