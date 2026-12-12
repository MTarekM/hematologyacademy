#!/usr/bin/env python3
"""Finish the two word sweeps: replace EVERY remaining occurrence of each op's from-form.

z349 replaced one occurrence per op, which left 26 spelling and 78 role-word ops with the old form
still in the same field (a row can carry the same word more than once). This replaces all of them
and then checks the payload's own post_check: no listed form survives anywhere in the bank.

usage: fix_word_sweep_remainder_2026-12-12.py [--write]
"""
import argparse, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build

ROOT = '/downloads/z299'
D = '/downloads'
FILES = [('spelling', 'british-spelling-fix-2026-12-12-aa09e3d6.json'),
         ('roles', 'british-role-words-fix-2026-12-12-bf6b7714.json')]
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    body = raw[raw.index('['):raw.rindex(']') + 1]
    items = json.loads(body)
    before = json.loads(body)
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d items' % (served_name, len(items)))
    touched = {}
    for label, fn in FILES:
        p = json.load(open(os.path.join(D, fn), encoding='utf-8'))
        n = 0
        for o in p['ops']:
            it = by[o['id']]
            idx = o.get('option_index')
            if idx not in (None, ''):
                i = int(idx)
                if o['from'] in it['options'][i]:
                    it['options'][i] = it['options'][i].replace(o['from'], o['to']); n += 1
                    touched.setdefault(o['id'], set()).add('options')
                continue
            f = o['field']
            cur = it.get(f)
            if isinstance(cur, str) and o['from'] in cur:
                it[f] = cur.replace(o['from'], o['to']); n += 1
                touched.setdefault(o['id'], set()).add(f)
        print('  %-9s %d fields rewritten (replace-all)' % (label, n))
        # the payload's own post_check: no listed form survives in the bank
        left = 0
        for o in p['ops']:
            it = by[o['id']]
            idx = o.get('option_index')
            cur = it['options'][int(idx)] if idx not in (None, '') else str(it.get(o['field']) or '')
            if o['from'] in cur and o['from'] != o['to']:
                left += 1
                print('  %-9s STILL PRESENT %s %s %r' % (label, o['id'], o['field'], o['from']))
        print('  %-9s ops whose from-form survives in its named field: %d of %d' % (label, left, len(p['ops'])))
        if left:
            raise SystemExit('STOP: %s post_check not met' % label)
    print('  containment:')
    bad = []
    for old, new in zip(before, items):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
            if diff - touched[old['id']]:
                bad.append((old['id'], sorted(diff - touched[old['id']])))
        elif enc(old) != enc(new):
            bad.append((old['id'], ['changed but never named']))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('    %d of %d records touched; every other record byte-identical' % (len(touched), len(items)))
    chunk = 'window.__UGDATA=' + enc(items)
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('./' + served_name, './' + name).replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(name) != 1 or served_name in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('  chunk      %s -> %s | build %s -> %s' % (served_name, name, build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, index.html, sw.js, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
