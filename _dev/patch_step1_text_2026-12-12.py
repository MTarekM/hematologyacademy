#!/usr/bin/env python3
"""Two text patches on served Step 1 rows, field-level, with a refusal guard on the served text.

The British repair arrives as whole-record copies; only the prose fields that differ are taken, so
ch, sec, ak and n stay as served. The narration patch arrives as before/after pairs and is applied
only where the served field equals the recorded before text.

usage: patch_step1_text_2026-12-12.py --british F --narration F [--write]
"""
import argparse, collections, hashlib, json, os, re, datetime

ROOT = '/downloads/z299'
KEEP = {'ak', 'n', 'ch', 'sec', 'qn'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--british', required=True)
    ap.add_argument('--narration', required=True)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--allow-refusals', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {x['id']: x for x in items}
    print('served chunk %s, items %d' % (served_name, len(items)))

    print('\nBRITISH  six items, prose fields only')
    applied = refused = 0
    for x in json.load(open(a.british, encoding='utf-8'))['items']:
        s = by.get(x['id'])
        if s is None:
            print('  REFUSED %-16s not in the served chunk' % x['id']); refused += 1; continue
        fields = [k for k in set(s) | set(x) if s.get(k) != x.get(k) and k not in KEEP]
        for k in fields:
            s[k] = x[k]
        print('  %-16s fields set: %s' % (x['id'], fields or 'none'))
        applied += 1
    print('  applied %d, refused %d' % (applied, refused))
    if refused:
        raise SystemExit('REFUSING: a British row did not resolve')

    print('\nNARRATION  ten items, one field each, guarded on the served text')
    napp = nref = 0
    refusals = []
    for r in json.load(open(a.narration, encoding='utf-8'))['fixes']:
        s = by.get(r['id'])
        if s is None:
            nref += 1; refusals.append((r['id'], r['field'], 'id not served')); continue
        f = r['field']
        if s.get(f) != r['field_before']:
            nref += 1; refusals.append((r['id'], f, 'served text is not the recorded before')); continue
        s[f] = r['field_after']
        napp += 1
        print('  %-16s %-11s set | final: %r' % (r['id'], f, (s[f] or '')[:90]))
    print('  applied %d, refused %d' % (napp, nref))
    for rid, f, why in refusals[:10]:
        print('    REFUSED %-16s %-11s %s' % (rid, f, why))
    if nref and not a.allow_refusals:
        raise SystemExit('REFUSING: %d narration rows no longer match the served bytes' % nref)
    if nref:
        print('  DROPPED %d rows: the patch was screened against step1-fbe239ce, not this chunk' % nref)

    print('\nGATES')
    print('  items %d' % len(items))
    print('  rows without ch %d | without sec %d | without ak %d'
          % (sum(1 for x in items if not x.get('ch')), sum(1 for x in items if not x.get('sec')),
             sum(1 for x in items if not x.get('ak'))))
    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    ch_count = collections.Counter(x.get('chapter') for x in items)
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/patch_step1_text_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/patch_step1_text_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
    nxtbuild = 'z%d' % (int(build[1:]) + 1)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    html2 = html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname).replace('content="%s"' % build, 'content="%s"' % nxtbuild)
    assert name in html2 and served_name not in html2 and build not in html2
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxtbuild)
    assert sw2 != sw
    entry = re.search(r'name="ha-entry" content="([^"]+)"', html).group(1)
    print('  build %s -> %s | chunk %s -> %s | registry %s -> %s' % (build, nxtbuild, served_name, name, oldreg[0], regname))
    if not a.write:
        print('\ndry run: nothing written'); return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump({'build': nxtbuild, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': nxtbuild, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    print('written %s, %s, index.html, sw.js, version.json, build.json' % (name, regname))


if __name__ == '__main__':
    main()
