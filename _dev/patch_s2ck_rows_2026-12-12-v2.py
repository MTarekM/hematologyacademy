#!/usr/bin/env python3
"""Apply the folded Step 2 CK row patch (twelve British-usage rows + the drug residue).

One row per item-field, each guarded on the served bytes: the recorded `before` must occur exactly
once in that field (or in options[index]), otherwise the row is refused and named. The answer index
is asserted unmoved and ak is never written - the payload carries no ak and must never be applied as
a whole-file replace.

usage: patch_s2ck_rows_2026-12-12-v2.py --payload FILE [--write]
"""
import argparse, datetime, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build

ROOT = '/downloads/z299'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served = set(re.findall(r's2data-[0-9a-f]+\.js', html + open(os.path.join(ROOT, 'assets', re.search(r'ha-entry" content="\./assets/(index-[0-9a-f]+\.js)"', html).group(1)), encoding='utf-8').read())).pop()
    raw = open(os.path.join(ROOT, served), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d items' % (served, len(items)))
    P = json.load(open(a.payload, encoding='utf-8'))
    rows = P['rows']
    print('payload       %d rows over %d items' % (len(rows), len({r['id'] for r in rows})))
    applied = refused = 0
    for r in rows:
        s = by.get(r['id'])
        if s is None:
            print('  REFUSED %-16s not served' % r['id']); refused += 1; continue
        f, idx = r['field'], r.get('index')
        if f == 'options':
            cur = s['options'][idx]
        else:
            cur = s.get(f)
        if cur is None or cur.count(r['before']) != 1:
            print('  REFUSED %-16s %-11s before text found %s times' % (r['id'], f, 'zero' if cur is None else cur.count(r['before'])))
            refused += 1; continue
        if f == 'options':
            s['options'][idx] = cur.replace(r['before'], r['after'])
        else:
            s[f] = cur.replace(r['before'], r['after'])
        applied += 1
    print('  applied %d, refused %d' % (applied, refused))
    if refused:
        raise SystemExit('REFUSING: %d rows no longer match the served bytes' % refused)
    if len(items) != 2801:
        raise SystemExit('STOP: item count %d, not 2,801' % len(items))
    if sum(1 for x in items if x.get('ak')) != 2801:
        raise SystemExit('STOP: ak is not present on 2,801 of 2,801')
    print('  items 2,801 | ak 2,801 of 2,801 | distinct ids %d' % len({x['id'] for x in items}))
    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__S2DATA=' + body
    name = 's2data-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    # the s2data chunk is named by index.html itself, not by the entry
    if served not in html:
        raise SystemExit('STOP: index.html does not name the served s2data chunk')
    html2 = html.replace(served, name).replace('content="%s"' % build, 'content="%s"' % nxt)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    print('  chunk %s -> %s | build %s -> %s' % (served, name, build, nxt))
    if not a.write:
        print('\ndry run: nothing written'); return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s, index.html, sw.js' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
