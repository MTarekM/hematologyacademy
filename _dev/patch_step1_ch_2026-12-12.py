#!/usr/bin/env python3
"""Add the missing ch key to the nine items z333 appended, deriving it from each row's own chapter.

Only ch is written. Every other field stays as served, so the row-level proof is: exactly one key
added, none removed, no value changed. The derivation refuses when chapter is missing or when the
payload's ch disagrees with chapter.

usage: patch_step1_ch_2026-12-12.py [--write]
"""
import argparse, collections, datetime, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build, bump_label

ROOT = '/downloads/z299'
PATCH = '/downloads/s1-pat-ch9-patch-2026-12-12-7531b60a.json'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d items' % (served_name, len(items)))
    rows = json.load(open(PATCH, encoding='utf-8'))['rows']
    print('rows          %d' % len(rows))
    added = 0
    for r in rows:
        s = by.get(r['id'])
        if s is None:
            raise SystemExit('STOP: %s is not served' % r['id'])
        if not s.get('chapter'):
            raise SystemExit('STOP: %s carries no chapter to derive ch from' % r['id'])
        if 'ch' in r and r['ch'] != s['chapter']:
            raise SystemExit('STOP: %s payload ch %r disagrees with chapter %r' % (r['id'], r['ch'], s['chapter']))
        if s.get('ch') == s['chapter']:
            print('  %-16s already carries ch %r' % (r['id'], s['ch'])); continue
        before = set(s)
        s['ch'] = s['chapter']
        if set(s) - before != {'ch'}:
            raise SystemExit('STOP: %s gained more than ch' % r['id'])
        print('  %-16s ch %r added from chapter' % (r['id'], s['ch']))
        added += 1
    print('\nGATES')
    if len(items) != 5529:
        raise SystemExit('STOP: item count %d' % len(items))
    print('  items %d (unchanged) | distinct ids %d' % (len(items), len({x['id'] for x in items})))
    print('  rows without ch now %d' % sum(1 for x in items if not x.get('ch')))
    print('  ch added on %d rows' % added)
    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    ch_count = collections.Counter(x.get('chapter') for x in items)
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/patch_step1_ch_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/patch_step1_ch_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
    nxt = next_build(ROOT)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    html2 = (html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
                 .replace('content="%s"' % build, 'content="%s"' % nxt))
    assert name in html2 and served_name not in html2 and build not in html2
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    assert sw2 != sw
    print('  chunk %s -> %s | registry %s -> %s | build %s -> %s'
          % (served_name, name, oldreg[0], regname, build, nxt))
    if not a.write:
        print('\ndry run: nothing written'); return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s, %s, index.html, sw.js' % (name, regname))
    return 0


if __name__ == '__main__':
    sys.exit(main())
