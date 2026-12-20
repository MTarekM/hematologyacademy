#!/usr/bin/env python3
"""One token in one stem: s1-heme-120 reads ileocaecal, a British form in a USMLE stem.

Only that stem is written. The guard requires the served stem to contain the British form exactly
once and nothing else to change, so the row-level proof is: before text gone, after text present,
every other field as served. The step guard runs before the write.

usage: patch_step1_heme120_2026-12-12.py [--write]
"""
import argparse, collections, datetime, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build
from step_guard import guard_step1

ROOT = '/downloads/z299'
TARGET = ('s1-heme-120', 'stem', 'ileocaecal', 'ileocecal')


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
    rid, field, was, now = TARGET
    s = by.get(rid)
    if s is None:
        raise SystemExit('STOP: %s is not served' % rid)
    if s.get(field, '').count(was) != 1:
        raise SystemExit('STOP: %s %s contains %r %d times' % (rid, field, was, s.get(field, '').count(was)))
    before = dict(s)
    s[field] = s[field].replace(was, now)
    changed = [k for k in set(before) | set(s) if before.get(k) != s.get(k)]
    if changed != [field]:
        raise SystemExit('STOP: %s changed more than %s: %s' % (rid, field, changed))
    print('  %-16s %s: %r -> %r' % (rid, field, was, now))
    print('  before text gone: %s | after text present: %s' % (was not in s[field], now in s[field]))
    added = 1
    print('\nGATES')
    if len(items) != 5529:
        raise SystemExit('STOP: item count %d' % len(items))
    print('  items %d (unchanged) | distinct ids %d' % (len(items), len({x['id'] for x in items})))
    print('  rows still carrying ileocaecal: %s' % ([x['id'] for x in items if 'ileocaecal' in (x.get('stem') or '')] or 'none'))
    guard_step1(items)
    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    ch_count = collections.Counter(x.get('chapter') for x in items)
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/patch_step1_heme120_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/patch_step1_heme120_2026-12-12.py'}}}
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
