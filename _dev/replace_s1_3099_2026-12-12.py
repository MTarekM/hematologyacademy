#!/usr/bin/env python3
"""Whole-row replace of s1-git-3099 with the newer payload row, fields stated.

The payload is newer than the served row: the lane measured "stem only" against its own earlier
spelling patch for that item, and that patch was never folded, so five fields differ. The answer
index must not move; ak, n, ch and sec are carried from the served row so a whole-row replace cannot
drop the fields the packer derives.

usage: replace_s1_3099_2026-12-12.py --payload FILE [--write]
"""
import argparse, collections, datetime, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build
from step_guard import guard_step1

ROOT = '/downloads/z299'
CARRY = ('ak', 'n', 'ch', 'sec', 'step')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {x['id']: x for x in items}
    rows = json.load(open(a.payload, encoding='utf-8'))
    rows = rows['items'] if isinstance(rows, dict) else rows
    x = [r for r in rows if r['id'] == 's1-git-3099'][0]
    s = by['s1-git-3099']
    if x.get('answer') != s.get('answer'):
        raise SystemExit('STOP: the answer index moves %r -> %r' % (s.get('answer'), x.get('answer')))
    fields = sorted(k for k in set(s) | set(x) if s.get(k) != x.get(k))
    print('row           s1-git-3099 | answer index %r unchanged' % x.get('answer'))
    print('fields that move: %s' % fields)
    for f in fields:
        print('  %-13s %d chars -> %d chars' % (f, len(str(s.get(f) or '')), len(str(x.get(f) or ''))))
    new = dict(x)
    for f in CARRY:
        if f in s and f not in new:
            new[f] = s[f]
    if new.get('ch') != new.get('chapter') and new.get('chapter'):
        raise SystemExit('STOP: ch %r disagrees with chapter %r' % (new.get('ch'), new.get('chapter')))
    items[items.index(s)] = new
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    guard_step1(items)
    body = enc(items); chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    mods = [{'ch': k, 'count': v} for k, v in collections.Counter(y.get('chapter') for y in items).most_common()]
    reg = {'generated_by': 'dev/replace_s1_3099_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/replace_s1_3099_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    html2 = (html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
                 .replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    print('  chunk %s -> %s | build %s -> %s | items %d' % (served_name, name, build, nxt, len(items)))
    if not a.write:
        print('\ndry run: nothing written'); return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s, %s' % (name, regname))
    return 0


if __name__ == '__main__':
    sys.exit(main())
