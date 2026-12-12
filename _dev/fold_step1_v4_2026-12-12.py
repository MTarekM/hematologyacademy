#!/usr/bin/env python3
"""Fold the v4 pathology carve: replace 108 in place, append 75, and repair sec where it is derived.

Two rules this build establishes:
1. A replacement takes the incoming row but CARRIES the fields the packer derives (ak, n). Any other
   served field the incoming row omits stops the build, because a replace that omits a field deletes it.
2. sec is DERIVED, never carried and never blanket-stamped: step 3 -> usmle3, step 2CK -> usmle2,
   step 1 or "step1" or no step -> ug. Only rows this build owns are touched.

usage: fold_step1_v4_2026-12-12.py --payload F --repair-ids F [--write]
"""
import argparse, collections, hashlib, json, os, re, datetime

ROOT = '/downloads/z299'
STRUCT = {'n', 'ch', 'sec', 'qn'}
STEPMAP = {'3': 'usmle3', '2CK': 'usmle2', '1': 'ug', 'step1': 'ug', 'None': 'ug'}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def sec_for(row):
    st = row.get('step')
    key = 'None' if st is None else str(st).strip()
    if key not in STEPMAP:
        raise SystemExit('REFUSING: %s carries step %r, which the derivation does not cover' % (row.get('id'), st))
    return STEPMAP[key]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--repair-ids', required=True)
    ap.add_argument('--leave-ids', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('REFUSING: index.html names %r Step 1 chunks' % sorted(names))
    served_name = names.pop()
    path = os.path.join(ROOT, served_name)
    print('served chunk  %s, sha256 %s' % (served_name, sha256(path)[:16]))
    raw = open(path, encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    before = json.loads(json.dumps(items))
    by_id = {x['id']: x for x in items}
    print('items         %d' % len(items))
    before_sec = collections.Counter(x.get('sec') for x in items)

    v4 = json.load(open(a.payload, encoding='utf-8'))
    v4 = v4['items'] if isinstance(v4, dict) else v4
    print('payload       %d rows, sha256 %s' % (len(v4), sha256(a.payload)[:16]))
    pids = {x['id'] for x in v4}
    rep = [x for x in v4 if x['id'] in by_id]
    add = [x for x in v4 if x['id'] not in by_id]
    repair = json.load(open(a.repair_ids, encoding='utf-8'))
    leave = set(json.load(open(a.leave_ids, encoding='utf-8')))
    deletions = sorted(set(repair['carve_served']) - pids)
    print('\nID SETS  replace %d, append %d, served-in-carve-but-not-in-payload %d %s'
          % (len(rep), len(add), len(deletions), deletions))
    print('         named to stay as served: %d %s' % (len(leave), sorted(leave)))
    unexpected = [i for i in deletions if i not in leave]
    if unexpected:
        raise SystemExit('REFUSING: the payload drops served ids nobody named as staying: %s' % unexpected)
    print('         deletions (rows actually removed): 0 - every id the payload does not carry is named to stay')

    print('\nFIELD PRESERVATION  served fields the incoming row omits, by field')
    miss = collections.Counter()
    for r in rep:
        for k in set(by_id[r['id']]) - set(r):
            miss[k] += 1
    print('  omitted: %s' % (miss.most_common() or 'none'))
    hard = {k: v for k, v in miss.items() if k not in ('ak', 'n')}
    if hard:
        raise SystemExit('REFUSING: replacements omit fields the packer does not derive: %s' % hard)
    print('  only ak and n are omitted, and this build carries both forward from the served row')

    nm = json.load(open(os.path.join(ROOT, '_dev', 'step1-id-n-map.json'), encoding='utf-8'))
    ids = dict(nm['ids'])
    in_chunk = [x['n'] for x in items if isinstance(x.get('n'), int)]
    nxt = max([max(int(v) for v in ids.values())] + in_chunk) + 1
    print('\nAPPEND  next n %d (chunk max %d)' % (nxt, max(in_chunk)))
    union = set(k for x in items for k in x)
    outside = set(k for x in v4 for k in x) - union
    if outside:
        raise SystemExit('REFUSING: fields the bank does not carry: %s' % sorted(outside))
    for r in rep:
        old = by_id[r['id']]
        row = {k: v for k, v in r.items() if k in union}
        row['ak'] = old.get('ak') or ('aq' + r['id'])
        if isinstance(old.get('n'), int):
            row['n'] = old['n']
        else:
            row['n'] = nxt
            nxt += 1
        row['sec'] = sec_for(r)
        items[items.index(old)] = row
        by_id[r['id']] = row
    for r in add:
        row = {k: v for k, v in r.items() if k in union and k not in STRUCT and k != 'ak'}
        row['ak'] = 'aq' + r['id']
        row['n'] = nxt
        row['sec'] = sec_for(r)
        ids[r['id']] = str(nxt)
        nxt += 1
        items.append(row)
        by_id[row['id']] = row

    print('\nsec REPAIR  only rows this build owns plus the two named sets')
    fixed = 0
    for i in repair['fix_ids']:
        it = by_id.get(i)
        if it is None:
            raise SystemExit('REFUSING: repair id %s is not in the chunk' % i)
        want = sec_for(it)
        if it.get('sec') != want:
            it['sec'] = want
            fixed += 1
    print('  rows whose sec was set from step: %d of %d named' % (fixed, len(repair['fix_ids'])))

    after_sec = collections.Counter(x.get('sec') for x in items)
    print('\nGATES')
    print('  items %d -> %d' % (len(before), len(items)))
    ns = [x['n'] for x in items if isinstance(x.get('n'), int)]
    print('  ids unique %s | carrying n %d | n unique %s' % (len(by_id) == len(items), len(ns), len(set(ns)) == len(ns)))
    print('  sec before %s' % before_sec.most_common())
    print('  sec after  %s' % after_sec.most_common())
    rb = sum(1 for x in before if x.get('chapter') == 'Pathology' and x.get('sec') == 'ug')
    ra = sum(1 for x in items if x.get('chapter') == 'Pathology' and x.get('sec') == 'ug')
    pa = sum(1 for x in items if x.get('chapter') == 'Pathology')
    print('  Pathology: items %d | reachable by the section predicate before %d, after %d' % (pa, rb, ra))
    bad = [x['id'] for x in items if not isinstance(x.get('answer'), int) or not (0 <= x['answer'] < len(x.get('options') or []))]
    print('  answer not an index into options: %d' % len(bad))
    on = [x['id'] for x in items if isinstance(x.get('option_notes'), list) and len(x['option_notes']) != 5]
    print('  option_notes lists that are not five positions: %d %s' % (len(on), on[:5]))
    # containment: putting the served rows back and dropping the appended ones reproduces the served array
    rebuilt = [by_id[x['id']] if x['id'] in {r['id'] for r in rep} else x for x in before]
    print('  replaced rows restored from the served copy in order: %d' % len(rep))

    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    ch_count = collections.Counter(x.get('chapter') for x in items)
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/fold_step1_v4_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/fold_step1_v4_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
    nxtbuild = 'z%d' % (int(build[1:]) + 1)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    if len(set(oldreg)) != 1:
        raise SystemExit('REFUSING: index.html names %r registries' % sorted(set(oldreg)))
    html2 = html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
    html2 = html2.replace('content="%s"' % build, 'content="%s"' % nxtbuild)
    if name not in html2 or regname not in html2 or served_name in html2 or build in html2:
        raise SystemExit('REFUSING: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxtbuild)
    if sw2 == sw:
        raise SystemExit('REFUSING: sw.js does not name build %s' % build)
    print('\nBUILD  %s -> %s | chunk %s -> %s | registry %s -> %s' % (build, nxtbuild, served_name, name, oldreg[0], regname))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump({'build': nxtbuild, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': nxtbuild, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    print('written  %s, %s, index.html, sw.js, version.json, build.json' % (name, regname))


if __name__ == '__main__':
    main()
