#!/usr/bin/env python3
"""Apply a row patch to the served Step 2 CK chunk, never as a whole-file replace.

The patch carries no ak and the served chunk carries ak on every item, so a whole-file write would
strip it and take every student's review history with it. This applies only the recorded field at
the recorded index, and refuses if the served value is not the recorded before text.

usage: patch_s2ck_rows_2026-12-12.py --patch F [--write]
"""
import argparse, hashlib, json, os, re, datetime

ROOT = '/downloads/z299'
sha = lambda b: hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--patch', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    p = json.load(open(a.patch, encoding='utf-8'))
    print('patch         %s, %d rows, base %s' % (p.get('kind'), len(p['rows']), p['base'].get('chunk')))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    name = re.findall(r's2data-[0-9a-f]+\.js', html)[0]
    path = os.path.join(ROOT, name)
    raw = open(path, encoding='utf-8').read()
    print('served chunk  %s, sha256 %s, bytes %d' % (name, sha(open(path, 'rb').read())[:16], os.path.getsize(path)))
    if sha(open(path, 'rb').read()) != p['base'].get('sha256'):
        raise SystemExit('REFUSING: the served chunk is not the patch base')
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {x['id']: x for x in items}
    print('items         %d, ak present on %d' % (len(items), sum(1 for x in items if x.get('ak'))))

    applied = 0
    touched = set()
    for r in p['rows']:
        it = by.get(r['id'])
        if it is None:
            raise SystemExit('REFUSING: %s is not in the served chunk' % r['id'])
        f = r['field']
        if f == 'options':
            opts = it.get('options') or []
            i = r['index']
            if not (0 <= i < len(opts)) or opts[i] != r['before']:
                raise SystemExit('REFUSING: %s options[%s] is not the recorded before text' % (r['id'], i))
            opts[i] = r['after']
        else:
            if (it.get(f) or '') != r['before']:
                raise SystemExit('REFUSING: %s.%s is not the recorded before text' % (r['id'], f))
            it[f] = r['after']
        applied += 1
        touched.add(r['id'])
        print('  %-16s %-9s [%s] applied' % (r['id'], f, r.get('index')))
    print('  rows %d, items touched %d' % (applied, len(touched)))
    print('  ak present after: %d of %d' % (sum(1 for x in items if x.get('ak')), len(items)))
    blob = json.dumps(items, ensure_ascii=False)
    print('  "theatre" occurrences in the patched bank: %d' % blob.count('theatre'))

    new = raw[:raw.index('[')] + blob + raw[raw.rindex(']') + 1:]
    newname = 's2data-%s.js' % hashlib.md5(new.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
    nxt = 'z%d' % (int(build[1:]) + 1)
    html2 = html.replace('./' + name, './' + newname).replace('content="%s"' % build, 'content="%s"' % nxt)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    assert sw2 != sw and newname in html2 and name not in html2
    print('  s2data %s -> %s | build %s -> %s' % (name, newname, build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, newname), 'w', encoding='utf-8').write(new)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    entry = re.search(r'name="ha-entry" content="([^"]+)"', html).group(1)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump({'build': nxt, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': nxt, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    print('written %s, index.html, sw.js, version.json, build.json' % newname)


if __name__ == '__main__':
    main()
