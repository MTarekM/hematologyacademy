#!/usr/bin/env python3
"""Empty the evidence field on the items whose evidence quotes the MSD page they cite.

The strip removes exposure and changes no question: only `evidence` is written, and every other
field is asserted byte-identical before and after. Nothing is paraphrased and nothing is rewritten.

usage: strip_msd_evidence_2026-12-12.py --payload FILE [--write]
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
    served = set(re.findall(r's2data-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {x['id']: x for x in items}
    rows = json.load(open(a.payload, encoding='utf-8'))['items']
    print('served chunk  %s, %d items' % (served, len(items)))
    print('payload       %d rows, all field=evidence' % len(rows))
    before = {x['id']: {k: v for k, v in x.items()} for x in items}
    cleared = 0
    for r in rows:
        s = by.get(r['item_id'])
        if s is None:
            raise SystemExit('STOP: %s is not served' % r['item_id'])
        if not (s.get('evidence') or ''):
            raise SystemExit('STOP: %s already carries no evidence' % r['item_id'])
        s['evidence'] = ''
        cleared += 1
    print('  cleared %d of %d' % (cleared, len(rows)))
    # nothing else moved
    moved = []
    for x in items:
        b = before[x['id']]
        d = sorted(k for k in set(b) | set(x) if b.get(k) != x.get(k))
        if d and d != ['evidence']:
            moved.append((x['id'], d))
    if moved:
        raise SystemExit('STOP: fields other than evidence moved: %s' % moved[:5])
    if len(items) != 2801:
        raise SystemExit('STOP: item count %d' % len(items))
    print('  items 2,801 | only `evidence` differs on the %d | ak on %d'
          % (cleared, sum(1 for x in items if x.get('ak'))))
    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__S2DATA=' + body
    name = 's2data-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    if served not in html:
        raise SystemExit('STOP: index.html does not name the served chunk')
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
