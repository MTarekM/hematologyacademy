#!/usr/bin/env python3
"""Fold the eight ask-spoiler repairs into the served Step 1 chunk.

FIELD PATCH, NOT AN OPTION PATCH. The served fold tool patches option text by index; this repair
rewrites the ask string on eight rows and nothing else, so a row is applied only when its current
ask is exactly the recorded before text. Nothing is copied from a payload row wholesale: the
payload's id names the row, and the one field it changes is written.

usage: fold_step1_ask_2026-12-16.py --manifest F [--write]
"""
import argparse, collections, hashlib, json, os, re, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
BASE = '2751384d21e9c3635656ed9e6ab02c2fa159a1fdf614563bedb80c111919a82c'


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load_chunk(path):
    raw = open(path, encoding='utf-8').read()
    if not raw.startswith('window.__UGDATA='):
        raise SystemExit('REFUSING: %s does not start with window.__UGDATA=' % path)
    return raw, json.loads(raw[len('window.__UGDATA='):])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--field', default='ask', help='the single field this run patches (ask, explanation, source_page, source_book)')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    man = json.load(open(a.manifest, encoding='utf-8'))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('REFUSING: index.html names %r Step 1 chunks' % sorted(names))
    served_name = names.pop()
    path = os.path.join(ROOT, served_name)
    digest = sha256(path)
    print('served chunk  %s, %d bytes, sha256 %s' % (served_name, os.path.getsize(path), digest[:16]))
    if digest != man['base_sha256']:
        raise SystemExit('REFUSING: served chunk sha256 %s is not the gated base %s' % (digest[:16], man['base_sha256'][:16]))
    if digest != BASE:
        raise SystemExit('REFUSING: served chunk is not the base this tool was written against')
    raw, items = load_chunk(path)
    print('items %d' % len(items))
    by_id = {x['id']: x for x in items}
    if len(by_id) != len(items):
        raise SystemExit('REFUSING: duplicate ids in the served chunk')

    print('\nAPPLY  ask patch, refusing any row whose current ask is not the recorded before')
    applied, refused = 0, []
    touched = set()
    for r in man['rows']:
        it = by_id.get(r['id'])
        if it is None:
            refused.append((r['id'], 'id not in the served chunk'))
            continue
        if it.get(a.field) != r['before']:
            refused.append((r['id'], 'current %s is not the recorded before: %r' % (a.field, (it.get(a.field) or '')[:70])))
            continue
        if it.get(a.field) == r['after']:
            refused.append((r['id'], 'already carries the after text'))
            continue
        it[a.field] = r['after']
        applied += 1
        touched.add(r['id'])
    print('  rows in the manifest %d | applied %d | refused %d' % (len(man['rows']), applied, len(refused)))
    for rid, why in refused:
        print('    REFUSED %-16s %s' % (rid, why))
    if refused:
        print('\nVERDICT REFUSED: nothing written.')
        return 1
    if applied != len(man['rows']):
        raise SystemExit('REFUSING: applied %d of %d' % (applied, len(man['rows'])))

    # reversal proof: restoring the before text must reproduce the served bytes exactly
    for r in man['rows']:
        by_id[r['id']][a.field] = r['before']
    back_text = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    print('  reversal reproduces the served bytes: %s' % (back_text == raw))
    if back_text != raw:
        raise SystemExit('REFUSING: restoring the before text does not reproduce the served chunk')
    for r in man['rows']:
        by_id[r['id']][a.field] = r['after']

    hem = [x for x in items if x.get('chapter') == 'Hematology and Oncology']
    c = collections.Counter(x['answer'] for x in hem)
    print('  Hematology and Oncology %d items, key spread %s' % (len(hem), [c.get(i, 0) for i in range(5)]))
    ch_count = collections.Counter(x.get('chapter') for x in items)
    print('  chapters %d, largest %s' % (len(ch_count), ch_count.most_common(3)))

    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.sha256(chunk.encode()).hexdigest()[:16]
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/fold_step1_ask_2026-12-16.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/fold_step1_ask_2026-12-16.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.sha256(regtext.encode()).hexdigest()[:16]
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
    new_bytes = os.path.getsize(os.path.join(ROOT, name))
    banks = sorted(set(re.findall(r's2data-[0-9a-f]+\.js', html)))
    if len(banks) != 1:
        raise SystemExit('REFUSING: index.html names %r bank chunks' % banks)
    bank_bytes = os.path.getsize(os.path.join(ROOT, banks[0]))
    total = new_bytes + bank_bytes
    gz = (len(zlib.compress(open(os.path.join(ROOT, name), 'rb').read(), 9))
          + len(zlib.compress(open(os.path.join(ROOT, banks[0]), 'rb').read(), 9)))
    pat = [
        (r'step1-[0-9a-f]{16}\.js [\d,]+ B', '%s %s B' % (name, format(new_bytes, ','))),
        (r'[\d,]+ B on disk, [\d,]+ B together',
         '%s B on disk, %s B together' % (format(bank_bytes, ','), format(total, ','))),
        (r'[\d,]+ B of that is what', '%s B of that is what' % format(gz, ',')),
        (r'the [\d.,]+ (?:MB|B) cannot compete', 'the %s B cannot compete' % format(total, ',')),
    ]
    for rx, rep in pat:
        html2, n = re.subn(rx, rep, html2, count=1)
        if n != 1:
            raise SystemExit('REFUSING: the page comment no longer carries %r' % rx)
    print('  comment rewritten from the files: chunk %s B, bank %s B, together %s B, gzip -9 %s B'
          % (format(new_bytes, ','), format(bank_bytes, ','), format(total, ','), format(gz, ',')))
    if name not in html2 or regname not in html2 or served_name in html2:
        raise SystemExit('REFUSING: index.html rewrite failed')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    nxt = next_build(ROOT)
    bump_label(ROOT, nxt)
    write_version(ROOT, nxt, __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('  label %s' % nxt)
    _, back = load_chunk(os.path.join(ROOT, name))
    print('\nREAD BACK  %d items, %d ids unique, the eight asks read back: %s'
          % (len(back), len({x['id'] for x in back}),
             all(x[a.field] == next(r['after'] for r in man['rows'] if r['id'] == x['id'])
                 for x in back if x['id'] in {r['id'] for r in man['rows']})))
    return 0


if __name__ == '__main__':
    sys.exit(main())
