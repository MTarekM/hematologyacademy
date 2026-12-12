#!/usr/bin/env python3
"""Apply the three Step 1 addenda as field-level patches and append the 92 unserved items.

Row-level, and the refusal is the point: a patch is applied only when the served text at the
recorded index (or the served distractors string) is exactly the recorded before text. The three
distractors repairs arrive as whole-record copies, so only the field is taken and the served
record is otherwise untouched - a whole-record write is how 83 rows of notes went missing on
9 December.

usage: fold_step1_addenda_2026-12-12.py --patch F --new-items F [--write]
"""
import argparse, collections, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
STRUCT = {'n', 'ch', 'sec', 'qn'}
LETTERS = 'ABCDE'


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load_chunk(path):
    t = open(path, encoding='utf-8').read()
    return t, json.loads(t[t.index('['):t.rindex(']') + 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--patch', default='')
    ap.add_argument('--remove-ids', default='')
    ap.add_argument('--new-items', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('REFUSING: index.html names %r Step 1 chunks' % sorted(names))
    served_name = names.pop()
    path = os.path.join(ROOT, served_name)
    digest = sha256(path)
    print('served chunk  %s, %d bytes, sha256 %s' % (served_name, os.path.getsize(path), digest[:16]))
    raw, items = load_chunk(path)
    by_id = {x['id']: x for x in items}
    print('items         %d, ids unique %s' % (len(items), len(by_id) == len(items)))
    if len(by_id) != len(items):
        raise SystemExit('REFUSING: duplicate ids in the served chunk')

    print('\nPATCH  field-level, refusing any row whose served text is not the recorded before')
    applied = refused = missing = 0
    patch_rows = json.load(open(a.patch, encoding='utf-8')) if a.patch else []
    refusals = []
    touched = set()
    for r in patch_rows:
        it = by_id.get(r['id'])
        if it is None:
            missing += 1
            refusals.append((r['id'], r['field'], 'id not in the served chunk'))
            continue
        f = r['field']
        if f == 'options':
            opts = it.get('options') or []
            i = r['index']
            if not (0 <= i < len(opts)):
                refused += 1
                refusals.append((r['id'], 'options[%s]' % i, 'index out of range'))
                continue
            if opts[i] != r['before']:
                refused += 1
                refusals.append((r['id'], 'options[%s]' % i, 'served text is not the recorded before'))
                continue
            opts[i] = r['after']
        elif f == 'distractors':
            if (it.get('distractors') or '') != r['before']:
                refused += 1
                refusals.append((r['id'], 'distractors', 'served string is not the recorded before'))
                continue
            it['distractors'] = r['after']
        else:
            raise SystemExit('REFUSING: unknown field %r on %s' % (f, r['id']))
        applied += 1
        touched.add(r['id'])
    print('  rows %d: applied %d, refused %d, missing %d, distinct items touched %d'
          % (applied + refused + missing, applied, refused, missing, len(touched)))
    for rid, f, why in refusals[:10]:
        print('    REFUSED %-16s %-14s %s' % (rid, f, why))
    if refused or missing:
        raise SystemExit('VERDICT REFUSED: nothing written')

    removed = []
    if a.remove_ids:
        drop = json.load(open(a.remove_ids, encoding='utf-8'))
        absent = [i for i in drop if i not in by_id]
        print('\nREMOVE  %d ids named, %d absent from the served chunk %s' % (len(drop), len(absent), absent))
        if absent:
            raise SystemExit('REFUSING: a named removal is not in the chunk - the carve and the chunk disagree')
        before_n = len(items)
        items = [x for x in items if x['id'] not in set(drop)]
        removed = drop
        by_id = {x['id']: x for x in items}
        print('  items %d -> %d' % (before_n, len(items)))
    print('\nAPPEND  the unserved items')
    new = json.load(open(a.new_items, encoding='utf-8'))
    new = new['items'] if isinstance(new, dict) else new
    union = set(k for x in items for k in x)
    outside = set(k for x in new for k in x) - union
    print('  fields on the new items that the served chunk does not carry: %s' % (sorted(outside) or 'none'))
    if outside:
        raise SystemExit('REFUSING: new fields would change the chunk key space')
    nm = json.load(open(os.path.join(ROOT, '_dev', 'step1-id-n-map.json'), encoding='utf-8'))
    ids = dict(nm['ids'])
    in_chunk = [x['n'] for x in items if isinstance(x.get('n'), int)]
    nxt = max([max(int(v) for v in ids.values())] + in_chunk) + 1
    print('  next n %d (chunk max %s, map max %s)' % (nxt, max(in_chunk), max(int(v) for v in ids.values())))
    added = []
    for r in new:
        if r['id'] in by_id:
            raise SystemExit('REFUSING: %s is already served' % r['id'])
        if r['id'] in ids:
            raise SystemExit('REFUSING: %s already has an n in the frozen map' % r['id'])
        row = {k: v for k, v in r.items() if k in union and k not in STRUCT and k != 'ak'}
        row['n'] = nxt
        row['ak'] = 'aq' + r['id']
        ids[r['id']] = str(nxt)
        nxt += 1
        items.append(row)
        by_id[row['id']] = row
        added.append(row['id'])
    print('  appended %d' % len(added))
    shape = tuple(sorted(items[-1]))
    shapes = collections.Counter(tuple(sorted(x)) for x in items[:-len(added)])
    print('  new item shape: %s' % ','.join(shape))
    print('  that shape already served elsewhere: %s (%d rows before this build)'
          % (shape in shapes, shapes.get(shape, 0)))

    print('\nGATES')
    ns = [x['n'] for x in items if isinstance(x.get('n'), int)]
    print('  items %d -> %d' % (len(items) - len(added), len(items)))
    print('  ids unique %s | carrying n %d | n unique %s' % (len(by_id) == len(items), len(ns), len(set(ns)) == len(ns)))
    bad = [x['id'] for x in items if not isinstance(x.get('answer'), int) or not (0 <= x['answer'] < len(x.get('options') or []))]
    print('  answer not an index into options: %d %s' % (len(bad), bad[:5]))
    on = [x['id'] for x in items if isinstance(x.get('option_notes'), list) and len(x['option_notes']) != 5]
    print('  option_notes lists that are not five positions: %d %s' % (len(on), on[:5]))
    ch_count = collections.Counter(x.get('chapter') for x in items)
    print('  chapters %d, largest %s' % (len(ch_count), ch_count.most_common(3)))

    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/fold_step1_addenda_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/fold_step1_addenda_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    print('\nBUILD  chunk %s (%d chars), registry %s (%d chars)' % (name, len(chunk), regname, len(regtext)))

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
    print('  build %s -> %s, chunk %s -> %s, registry %s -> %s' % (build, nxtbuild, served_name, name, oldreg[0], regname))

    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    import datetime
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    if removed:
        json.dump({'what': 'carve reconciliation: ids removed from the served Step 1 chunk',
                   'ids': removed,
                   'reason': 'the newer carve (s1-pat-unserved-222-fold-v3, sha 72dfd8af) excludes them for a '
                             'key-position run, so they were served for one build only by superseding payload v2',
                   'at': at}, open(os.path.join(ROOT, '_dev', 'removed-ids-2026-12-12.json'), 'w'), indent=1)
    json.dump({'build': nxtbuild, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    if removed:
        json.dump({'what': 'carve reconciliation: ids removed from the served Step 1 chunk',
                   'ids': removed,
                   'reason': 'the newer carve (s1-pat-unserved-222-fold-v3, sha 72dfd8af) excludes them for a '
                             'key-position run, so they were served for one build only by superseding payload v2',
                   'at': at}, open(os.path.join(ROOT, '_dev', 'removed-ids-2026-12-12.json'), 'w'), indent=1)
    json.dump({'build': nxtbuild, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    print('written  %s, %s, index.html, sw.js, version.json, build.json' % (name, regname))


if __name__ == '__main__':
    main()
