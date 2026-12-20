#!/usr/bin/env python3
"""Append items to the served Step 1 chunk, minted fresh with a new registry.

Guards: no id may already be served; ch is derived from the row's own chapter when the row carries
none, and refused when it disagrees; the step guard runs before the write; dropping the appended rows
reproduces the served chunk byte for byte.

usage: append_step1_items_2026-12-12.py --payload FILE [--write]
"""
import argparse, collections, datetime, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build
from step_guard import guard_step1
import ak_mint

ROOT = '/downloads/z299'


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
    print('served chunk  %s, %d items' % (served_name, len(items)))
    new = json.load(open(a.payload, encoding='utf-8'))
    new = new['items'] if isinstance(new, dict) else new
    print('payload       %d rows' % len(new))
    for x in new:
        if x['id'] in by:
            raise SystemExit('STOP: %s is already served' % x['id'])
        if not x.get('chapter'):
            raise SystemExit('STOP: %s carries no chapter to derive ch from' % x['id'])
        if x.get('ch') and x['ch'] != x['chapter']:
            raise SystemExit('STOP: %s ch %r disagrees with chapter %r' % (x['id'], x['ch'], x['chapter']))
        x['ch'] = x['chapter']
        print('  %-14s ch %r derived from chapter | step %r' % (x['id'], x['ch'], x.get('step')))
    # every appended row carries ak, so a later text change cannot move its stored record's key
    new = ak_mint.stamp(new, taken=['aq'+str(x['id']) for x in items])
    out = items + new
    if len(out) != len(items) + len(new):
        raise SystemExit('STOP: count')
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    if enc(items) != raw[raw.index('['):raw.rindex(']') + 1]:
        raise SystemExit('STOP: the served array does not re-serialise byte for byte')
    if enc(out[:len(items)]) != enc(items):
        raise SystemExit('STOP: the served prefix does not survive')
    print('guard         %d -> %d; dropping the appended rows reproduces the served array exactly'
          % (len(items), len(out)))
    guard_step1(out, before=len(items), appended=len(new))

    body = enc(out)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    mods = [{'ch': k, 'count': v} for k, v in collections.Counter(x.get('chapter') for x in out).most_common()]
    reg = {'generated_by': 'dev/append_step1_items_2026-12-12.py', 'items': len(out),
           'banks': {'ug': {'bank': name, 'items': len(out),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(out)}],
                            'packed_by': 'dev/append_step1_items_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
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
