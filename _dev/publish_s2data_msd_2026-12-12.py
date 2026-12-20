#!/usr/bin/env python3
"""Step 2 CK chunk: the 103-row MSD evidence strip and the four dead citation urls.

The strip empties the `evidence` field on 103 named ids; 98 of them are already empty from z346,
so the live change is the five the page store only made checkable today. The url fixes rewrite
`source_url` on four items from the cited url to the live one, each guarded on the cited url still
being what the row carries. Nothing else in the chunk moves.

usage: publish_s2data_msd_2026-12-12.py [--write]
"""
import argparse, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build

ROOT = '/downloads/z299'
D = '/downloads'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r's2data-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    body = raw[raw.index('['):raw.rindex(']') + 1]
    items = json.loads(body)
    by = {x['id']: x for x in items}
    before = json.loads(body)
    print('served chunk  %s, %d items' % (served_name, len(items)))
    if enc(items) != body:
        raise SystemExit('STOP: the served array does not re-serialise byte for byte')

    touched = {}

    strip = json.load(open(os.path.join(D, 'msd-strip-payload-evidence-LIVE-103-2026-12-12.json'), encoding='utf-8'))
    already = 0
    for r in strip['items']:
        it = by.get(r['item_id'])
        if it is None:
            raise SystemExit('STOP: %s is not served' % r['item_id'])
        if 'evidence' not in it:
            raise SystemExit('STOP: %s carries no evidence field' % r['item_id'])
        if (it['evidence'] or '') == '':
            already += 1
            continue
        if r['field'] != 'evidence':
            raise SystemExit('STOP: %s payload field is %r, not evidence' % (r['item_id'], r['field']))
        print('  strip      %-14s evidence %d -> 0 chars' % (r['item_id'], len(it['evidence'])))
        it['evidence'] = ''
        touched.setdefault(r['item_id'], set()).add('evidence')
    print('  strip      %d already empty, %d emptied now, %d named in the payload'
          % (already, len(strip['items']) - already, len(strip['items'])))

    fixes = json.load(open(os.path.join(D, 'served-msd-url-404-fixes-2026-12-12.json'), encoding='utf-8'))
    for f in fixes['fixes']:
        for i in f['item_ids']:
            it = by.get(i)
            if it is None:
                raise SystemExit('STOP: %s is not served' % i)
            if it.get('source_url') != f['cited_url']:
                raise SystemExit('STOP: %s source_url is not the cited url this fix was cut against' % i)
            it['source_url'] = f['live_url']
            touched.setdefault(i, set()).add('source_url')
            print('  url        %-14s source_url -> %s' % (i, f['live_url']))
    print('  url        %d items rewritten, %d distinct urls' % (fixes['items_affected'], fixes['urls_affected']))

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
    print('    %d of %d records touched; every other record byte-identical; named records differ only as named'
          % (len(touched), len(items)))
    left = sum(1 for x in items if x.get('evidence'))
    print('  evidence   non-empty evidence across the chunk: %d before, %d after'
          % (sum(1 for x in before if x.get('evidence')), left))

    new_body = enc(items)
    chunk = 'window.__S2DATA=' + new_body
    name = 's2data-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('./' + served_name, './' + name).replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(name) != 1 or served_name in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('  chunk      %s -> %s (%d -> %d B) | build %s -> %s'
          % (served_name, name, len(raw.encode()), len(chunk.encode()), build, nxt))
    if not a.write:
        open('/tmp/publish_s2data_chunk.js', 'w', encoding='utf-8').write(chunk)
        print('\ndry run: wrote /tmp/publish_s2data_chunk.js, tree untouched')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, index.html, sw.js, version.json, build.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
