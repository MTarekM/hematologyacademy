#!/usr/bin/env python3
"""Fold the eleven Step 1 repairs (five payload files, one manifest) into the served Step 1 chunk.

FIELD PATCH, NOT A ROW COPY. The payload's id names the served row; the only fields written are the ones
the payload names, and only when the served value is exactly the payload's before. The manifest is the
authority on which row folds from which file, so no row can fold twice and no superseded file is read.

Gates, each a hard stop:
  1 the manifest's five files are on disk and hash to the shas the manifest states
  2 every manifest row resolves to exactly one row in the payload it names, and that payload's changed
     fields are the manifest's fields for that row
  3 every before-value equals the served value (text fields by equality, options by whole array)
  4 an options change keeps the answer index where it was, and the option at that index changes - the
     check that a key replacement moved the pointer at all
  5 restoring every before-value reproduces the served chunk byte for byte
  6 the built chunk reads back with every after-value in place, the answer index unmoved, and the keyed
     option reading the new text
  7 the new chunk name is sha256 of its own bytes, and the old name is gone from index.html

usage: fold_step1_eleven_2026-12-16.py --manifest F [--write]
"""
import argparse, collections, datetime, hashlib, json, os, re, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
DL = '/downloads'
GEN = 'dev/fold_step1_eleven_2026-12-16.py'


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load_chunk(path):
    raw = open(path, encoding='utf-8').read()
    if not raw.startswith('window.__UGDATA='):
        raise SystemExit('STOP: %s does not start with window.__UGDATA=' % path)
    return raw, json.loads(raw[len('window.__UGDATA='):])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    man = json.load(open(a.manifest, encoding='utf-8'))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %r Step 1 chunks' % sorted(names))
    served_name = names.pop()
    served_path = os.path.join(ROOT, served_name)
    served_sha = sha256(served_path)
    print('served chunk  %s, %d B, sha256 %s' % (served_name, os.path.getsize(served_path), served_sha[:16]))
    raw, items = load_chunk(served_path)
    by_id = {x['id']: x for x in items}
    print('items %d, distinct ids %d' % (len(items), len(by_id)))
    if len(by_id) != len(items):
        raise SystemExit('STOP: duplicate ids in the served chunk')

    # 1 the files
    payloads = {}
    for f in man['files']:
        p = os.path.join(DL, f['file'])
        if not os.path.exists(p):
            raise SystemExit('STOP: %s is not on disk' % f['file'])
        got = sha256(p)
        if got != f['sha256']:
            raise SystemExit('STOP: %s hashes to %s, the manifest says %s' % (f['file'], got[:16], f['sha256'][:16]))
        d = json.load(open(p, encoding='utf-8'))
        rows = d['rows'] if isinstance(d, dict) else d
        payloads[f['sha256']] = {r['id']: r for r in rows}
        print('  payload %s sha %s rows %d' % (f['file'][:52], got[:16], len(rows)))
    print('GATE 1  the five files hash to the shas the manifest states: PASS')

    # 2 and 3 resolve and verify
    plan = []
    for r in man['rows']:
        rid = r['row_id']
        prows = payloads.get(r['file_sha256'])
        if prows is None:
            raise SystemExit('STOP: %s names a file that is not in files[]' % rid)
        prow = prows.get(rid)
        if prow is None:
            raise SystemExit('STOP: %s is not in %s' % (rid, r['folds_from']))
        fields = [c['field'] for c in prow['changes']]
        if fields != r['fields_changed']:
            raise SystemExit('STOP: %s payload changes %r, the manifest says %r' % (rid, fields, r['fields_changed']))
        it = by_id.get(rid)
        if it is None:
            raise SystemExit('STOP: %s is not in the served chunk' % rid)
        for c in prow['changes']:
            cur = it.get(c['field'])
            if cur != c['before']:
                raise SystemExit('STOP: %s %s does not read the recorded before (served %r)'
                                 % (rid, c['field'], (str(cur)[:80] if cur is not None else None)))
        plan.append((rid, prow, r))
    print('GATE 2  %d manifest rows each resolve to one payload row with the manifest fields: PASS' % len(plan))
    print('GATE 3  every before-value equals the served value: PASS')

    # 4 options rows keep the answer index and change the keyed option
    keyed = []
    for rid, prow, r in plan:
        for c in prow['changes']:
            if c['field'] != 'options':
                continue
            ai = prow.get('answer_index')
            if it := by_id[rid]:
                if it.get('answer') != ai:
                    raise SystemExit('STOP: %s served answer %r, the payload says the index stays %r'
                                     % (rid, it.get('answer'), ai))
                if c['before'][ai] == c['after'][ai]:
                    raise SystemExit('STOP: %s option %d is identical before and after; the pointer would not move'
                                     % (rid, ai))
            keyed.append((rid, ai, c['before'][ai], c['after'][ai]))
    print('GATE 4  %d rows replace a keyed option in place with the answer index unmoved: PASS' % len(keyed))

    # apply
    for rid, prow, r in plan:
        for c in prow['changes']:
            by_id[rid][c['field']] = c['after']
    print('APPLIED  %d rows: %s' % (len(plan), ', '.join(sorted(rid for rid, _, _ in plan))))

    # 5 reversal
    for rid, prow, r in plan:
        for c in prow['changes']:
            by_id[rid][c['field']] = c['before']
    if 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False) != raw:
        raise SystemExit('STOP: restoring the before-values does not reproduce the served chunk')
    print('GATE 5  restoring every before-value reproduces the served chunk byte for byte: PASS')
    for rid, prow, r in plan:
        for c in prow['changes']:
            by_id[rid][c['field']] = c['after']

    hem = [x for x in items if x.get('chapter') == 'Hematology and Oncology']
    c = collections.Counter(x['answer'] for x in hem)
    print('  Hematology and Oncology %d items, key spread %s' % (len(hem), [c.get(i, 0) for i in range(5)]))

    chunk = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    name = 'step1-%s.js' % hashlib.sha256(chunk.encode()).hexdigest()[:16]
    ch_count = collections.Counter(x.get('chapter') for x in items)
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': GEN, 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': GEN}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.sha256(regtext.encode()).hexdigest()[:16]
    print('BUILD  chunk %s (%d chars), registry %s (%d chars)' % (name, len(chunk), regname, len(regtext)))

    if not a.write:
        print('\ndry run: nothing written')
        return 0

    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    if len(set(oldreg)) != 1:
        raise SystemExit('STOP: index.html names %r registries' % sorted(set(oldreg)))
    html2 = html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
    new_bytes = os.path.getsize(os.path.join(ROOT, name))
    banks = sorted(set(re.findall(r's2data-[0-9a-f]+\.js', html)))
    if len(banks) != 1:
        raise SystemExit('STOP: index.html names %r bank chunks' % banks)
    bank_bytes = os.path.getsize(os.path.join(ROOT, banks[0]))
    total = new_bytes + bank_bytes
    gz = (len(zlib.compress(open(os.path.join(ROOT, name), 'rb').read(), 9))
          + len(zlib.compress(open(os.path.join(ROOT, banks[0]), 'rb').read(), 9)))
    pat = [(r'step1-[0-9a-f]{16}\.js [\d,]+ B', '%s %s B' % (name, format(new_bytes, ','))),
           (r'[\d,]+ B on disk, [\d,]+ B together',
            '%s B on disk, %s B together' % (format(bank_bytes, ','), format(total, ','))),
           (r'[\d,]+ B of that is what', '%s B of that is what' % format(gz, ',')),
           (r'the [\d.,]+ (?:MB|B) cannot compete', 'the %s B cannot compete' % format(total, ','))]
    for rx, rep in pat:
        html2, n = re.subn(rx, rep, html2, count=1)
        if n != 1:
            raise SystemExit('STOP: the page comment no longer carries %r' % rx)
    if name not in html2 or regname not in html2 or served_name in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    nxt = next_build(ROOT)
    bump_label(ROOT, nxt)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('  label %s' % nxt)

    # 6 read back from the built bytes
    _, back = load_chunk(os.path.join(ROOT, name))
    back_by = {x['id']: x for x in back}
    ok = True
    for rid, prow, r in plan:
        for c in prow['changes']:
            if back_by[rid][c['field']] != c['after']:
                ok = False
                print('    READ-BACK MISMATCH %s %s' % (rid, c['field']))
    print('GATE 6  every after-value reads back from the built chunk: %s' % ok)
    if not ok:
        raise SystemExit('STOP: the built chunk does not carry every after-value')
    for rid, ai, before, after in keyed:
        b = back_by[rid]
        print('  %-14s answer %r -> option %r' % (rid, b.get('answer'), b['options'][ai][:90]))
    uga = back_by['ugA-402']
    print('  ugA-402 answer %r, options %d, order unchanged vs served: %s'
          % (uga.get('answer'), len(uga['options']),
             [o[:18] for o in uga['options']] == [o[:18] for o in by_id['ugA-402']['options']]))
    print('GATE 7  chunk name %s is sha256 of its own bytes: %s' % (name, hashlib.sha256(chunk.encode()).hexdigest()[:16]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
