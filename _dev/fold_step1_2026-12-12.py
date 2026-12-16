#!/usr/bin/env python3
"""Fold the option lane's 219 repaired rows and the seven new Step 1 items into the served chunk.

ROW-LEVEL PATCH, and the refusal is the point: a row is applied only when the item's current option
text at the recorded index is exactly the recorded before text. The patched-item files were
regenerated from step1-2ca54b3f, so a whole-record copy would silently revert anything that changed
between the bases; nothing here copies a record, it writes one option string.

The seven new items are appended, not patched: no served id is touched, and each takes only fields
the served chunk already carries somewhere, plus `n` from the frozen map and `ak`.

usage: fold_step1_2026-12-12.py --manifest F --new-items F [--write]
"""
import argparse, collections, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
STRUCT = {'n', 'ch', 'sec', 'qn'}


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
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--new-items', required=True)
    ap.add_argument('--n-file', help='JSON {id: n or "absent"}: the assignment record for new items')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    man = json.load(open(a.manifest, encoding='utf-8'))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('index.html names %r Step 1 chunks' % sorted(names))
    served_name = names.pop()
    path = os.path.join(ROOT, served_name)
    digest = sha256(path)
    print('served chunk  %s, %d bytes, sha256 %s' % (served_name, os.path.getsize(path), digest[:16]))
    want = man['verified_against_current']['file_sha256']
    print('manifest base %s, matches: %s' % (want[:16], digest == want))
    if digest != want:
        raise SystemExit('REFUSING: the served chunk is not the base the manifest verified against')

    raw, items = load_chunk(path)
    print('items %d' % len(items))
    by_id = {x['id']: x for x in items}
    if len(by_id) != len(items):
        raise SystemExit('REFUSING: duplicate ids in the served chunk')

    print('\nAPPLY  row-level patch, refusing any row whose current text is not the recorded before')
    applied = refused = missing = 0
    refusals = []
    touched_ids = set()
    for ch in man['chapters']:
        pf = '/downloads/' + ch['payload_file']
        if not os.path.exists(pf):
            raise SystemExit('REFUSING: %s is missing' % ch['payload_file'])
        if sha256(pf) != ch['payload_sha256']:
            raise SystemExit('REFUSING: %s sha256 does not match the manifest' % ch['payload_file'])
        for r in json.load(open(pf, encoding='utf-8'))['rows']:
            it = by_id.get(r['id'])
            if it is None:
                missing += 1
                refusals.append((r['id'], r['index'], 'id not in the served chunk'))
                continue
            opts = it.get('options') or []
            i = r['index']
            if not (0 <= i < len(opts)):
                refused += 1
                refusals.append((r['id'], i, 'index out of range (%d options)' % len(opts)))
                continue
            if opts[i] != r['before']:
                refused += 1
                refusals.append((r['id'], i, 'current text is not the recorded before: %r' % opts[i][:70]))
                continue
            opts[i] = r['after']
            applied += 1
            touched_ids.add(r['id'])
    print('  rows in the manifest: %d' % man['total_rows'])
    print('  applied %d, refused %d, ids missing %d, distinct items touched %d'
          % (applied, refused, missing, len(touched_ids)))
    for rid, i, why in refusals[:20]:
        print('    REFUSED %-20s [%s] %s' % (rid, i, why))
    if refused or missing:
        print('\nVERDICT REFUSED: %d rows refused. Nothing written.' % (refused + missing))
        return 1

    print('\nAPPEND  the seven new items')
    new = json.load(open(a.new_items, encoding='utf-8'))
    union = set(k for x in items for k in x)
    outside = set(k for x in new for k in x) - union
    print('  fields on the new items that the served chunk does not already carry: %s' % (sorted(outside) or 'none'))
    if outside:
        raise SystemExit('REFUSING: new fields would change the chunk key space')
    # v2026-12-16: n IS NEVER MINTED HERE. It used to be max(chunk, map) + 1 per appended row, which
    # for a haematology item is 10,236 - a chapter-wide counter that the bank does not use. Measured on
    # the served chunk: 4,592 of 5,649 items carry an n, 1,057 carry none, and the chapter's multi-item
    # topics run a sequence in the 2100s. So n comes from the assignment record (--n-file) or is
    # absent; a payload n that the record does not name is refused rather than trusted.
    nmap = {}
    if a.n_file:
        nmap = {k: v for k, v in json.load(open(a.n_file, encoding='utf-8')).items()}
    added, filled_n, absent_n = [], [], []
    for r in new:
        if r['id'] in by_id:
            raise SystemExit('REFUSING: %s is already served' % r['id'])
        row = {k: v for k, v in r.items() if k in union and k not in STRUCT}
        man_n = nmap.get(r['id'], None)
        if man_n is None:
            raise SystemExit('REFUSING: %s has no entry in the n assignment record; this tool does not '
                             'mint an n' % r['id'])
        if str(man_n).lower() in ('absent', 'none', ''):
            if r.get('n') is not None:
                raise SystemExit('REFUSING: %s carries n %r but the record marks it absent' % (r['id'], r.get('n')))
            absent_n.append(r['id'])
        else:
            if r.get('n') is not None and str(r.get('n')) != str(man_n):
                raise SystemExit('REFUSING: %s carries n %r, the record says %r' % (r['id'], r.get('n'), man_n))
            row['n'] = int(man_n) if str(man_n).isdigit() else man_n
            filled_n.append((r['id'], row['n']))
        row['ak'] = 'aq' + r['id']
        items.append(row)
        by_id[row['id']] = row
        added.append(row['id'])
    print('  n census: %d absent by the record%s, %d set from the record%s; no n was minted'
          % (len(absent_n), (' (%s)' % ', '.join(absent_n)) if absent_n else '',
             len(filled_n), (' (%s)' % ', '.join('%s=%s' % x for x in filled_n)) if filled_n else ''))
    print('  appended %d: %s' % (len(added), ', '.join(added)))
    shape = tuple(sorted(items[-1]))
    shapes = collections.Counter(tuple(sorted(x)) for x in items[:-len(added)])
    print('  new item shape: %s' % ','.join(shape))
    print('  that shape already served elsewhere: %s (%d rows before this build)' % (shape in shapes, shapes.get(shape, 0)))

    print('\nGATES')
    ns = [x['n'] for x in items if 'n' in x]
    non = [x['id'] for x in items if 'n' not in x]
    print('  items %d, ids unique %s, items carrying n %d (without n %d %s), n unique %s'
          % (len(items), len(by_id) == len(items), len(ns), len(non), non[:5], len(set(ns)) == len(ns)))
    bad = [x['id'] for x in items if not isinstance(x.get('answer'), int) or not (0 <= x['answer'] < len(x.get('options') or []))]
    print('  items whose answer is not an index into their options: %d %s' % (len(bad), bad[:5]))
    print('  five options: %d of %d' % (sum(1 for x in items if len(x.get('options') or []) == 5), len(items)))
    hem = [x for x in items if x.get('chapter') == 'Hematology and Oncology']
    c = collections.Counter(x['answer'] for x in hem)
    print('  Hematology and Oncology %d items, key spread %s' % (len(hem), [c.get(i, 0) for i in range(5)]))
    ch_count = collections.Counter(x.get('chapter') for x in items)
    print('  chapters %d, largest %s' % (len(ch_count), ch_count.most_common(3)))

    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/fold_step1_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items), 'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/fold_step1_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    print('\nBUILD  chunk %s (%d chars), registry %s (%d chars)' % (name, len(chunk), regname, len(regtext)))
    print('  registry items %d, chapters %d' % (reg['items'], len(mods)))

    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    html2 = html.replace('./' + served_name, './' + name)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    if len(set(oldreg)) != 1:
        raise SystemExit('REFUSING: index.html names %r registries' % sorted(set(oldreg)))
    html2 = html2.replace('./' + oldreg[0], './' + regname)
    html2 = html2.replace('content="z315"', 'content="z316"')
    if name not in html2 or regname not in html2 or served_name in html2 or 'z316' not in html2:
        raise SystemExit('REFUSING: index.html rewrite failed')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = 'z315';", "const BUILD = 'z316';")
    if "const BUILD = 'z316';" not in sw2:
        raise SystemExit('REFUSING: sw.js BUILD not rewritten')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    nm['ids'] = ids
    json.dump(nm, open(nmap_path, 'w', encoding='utf-8'), indent=1)
    print('  written %s (%d B), %s (%d B), index.html, sw.js, the n map'
          % (name, os.path.getsize(os.path.join(ROOT, name)), regname, os.path.getsize(os.path.join(ROOT, regname))))

    print('\nREAD BACK  the written chunk, parsed again')
    _, back = load_chunk(os.path.join(ROOT, name))
    print('  items %d, ids unique %s' % (len(back), len({x['id'] for x in back}) == len(back)))
    bib = {x['id']: x for x in back}
    ok = 0
    for ch in man['chapters']:
        for r in json.load(open('/downloads/' + ch['payload_file'], encoding='utf-8'))['rows']:
            if bib[r['id']]['options'][r['index']] == r['after']:
                ok += 1
    print('  patched options present as given: %d of %d' % (ok, man['total_rows']))
    print('  new items present: %d of %d' % (sum(1 for i in added if i in bib), len(added)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
