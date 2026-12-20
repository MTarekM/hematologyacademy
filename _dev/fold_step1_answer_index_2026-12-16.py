#!/usr/bin/env python3
"""Fold the answer-index repairs (nine rows, two payload files) into the served Step 1 chunk.

ONE FIELD, `answer`, AND NOTHING ELSE. Each item names the served index, the option text that index points
at, the index it moves to, and the option text there. All four are checked against the served chunk before
the move, so a payload written against a stale bank is refused rather than applied to the wrong option.

usage: fold_step1_answer_index_2026-12-16.py --payload F [--payload F ...] [--write]
"""
import argparse, datetime, hashlib, json, os, re, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
GEN = 'dev/fold_step1_answer_index_2026-12-16.py'


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', action='append', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %r Step 1 chunks' % sorted(names))
    served_name = names.pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    items = json.loads(raw[len('window.__UGDATA='):])
    by = {x['id']: x for x in items}
    print('served chunk %s, %d items, sha256 %s' % (served_name, len(items), sha256(os.path.join(ROOT, served_name))[:16]))

    plan = []
    seen = set()
    for p in a.payload:
        d = json.load(open(p, encoding='utf-8'))
        if d.get('target_field') != 'answer':
            raise SystemExit('STOP: %s targets %r, not answer' % (p, d.get('target_field')))
        newtext = {r['id']: r.get('new_keyed_option') for r in (d.get('rows') or [])}
        for it in d['items']:
            rid = it['id']
            if rid in seen:
                raise SystemExit('STOP: %s appears in two payloads' % rid)
            seen.add(rid)
            row = by.get(rid)
            if row is None:
                raise SystemExit('STOP: %s is not in the served chunk' % rid)
            b, aft = it['before'], it['changes']
            if list(aft) != ['answer']:
                raise SystemExit('STOP: %s changes %r, this fold writes only answer' % (rid, list(aft)))
            if row.get('answer') != b['answer']:
                raise SystemExit('STOP: %s served answer %r, the payload says %r' % (rid, row.get('answer'), b['answer']))
            if row['options'][b['answer']] != b['answer_text']:
                raise SystemExit('STOP: %s served option %d is not the quoted before text' % (rid, b['answer']))
            atext = it.get('after_text') or newtext.get(rid)
            if atext is None:
                raise SystemExit('STOP: %s carries no after text in either shape' % rid)
            if row['options'][aft['answer']] != atext:
                raise SystemExit('STOP: %s option %d is not the quoted after text' % (rid, aft['answer']))
            plan.append((rid, row, b['answer'], aft['answer'], atext))
        print('  payload %s sha %s items %d' % (os.path.basename(p)[:46], sha256(p)[:16], len(d['items'])))
    print('GATES  %d rows: served index, served before-text and target after-text all match: PASS' % len(plan))

    for rid, row, before, after, _ in plan:
        row['answer'] = after
    for rid, row, before, after, _ in plan:
        row['answer'] = before
    if 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False) != raw:
        raise SystemExit('STOP: restoring the before indices does not reproduce the served chunk')
    print('REVERSAL  restoring every before index reproduces the served chunk byte for byte: PASS')
    for rid, row, before, after, _ in plan:
        row['answer'] = after

    chunk = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    name = 'step1-%s.js' % hashlib.sha256(chunk.encode()).hexdigest()[:16]
    import collections
    ch = collections.Counter(x.get('chapter') for x in items)
    mods = [{'ch': k, 'count': v} for k, v in ch.most_common()]
    reg = {'generated_by': GEN, 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': GEN}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.sha256(regtext.encode()).hexdigest()[:16]
    print('BUILD  chunk %s (%d chars), registry %s' % (name, len(chunk), regname))

    if not a.write:
        print('dry run: nothing written')
        return 0

    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    if len(set(oldreg)) != 1:
        raise SystemExit('STOP: index.html names %r registries' % sorted(set(oldreg)))
    html2 = html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
    new_bytes = os.path.getsize(os.path.join(ROOT, name))
    banks = sorted(set(re.findall(r's2data-[0-9a-f]+\.js', html)))
    bank_bytes = os.path.getsize(os.path.join(ROOT, banks[0]))
    total = new_bytes + bank_bytes
    gz = (len(zlib.compress(open(os.path.join(ROOT, name), 'rb').read(), 9))
          + len(zlib.compress(open(os.path.join(ROOT, banks[0]), 'rb').read(), 9)))
    for rx, rep in [(r'step1-[0-9a-f]{16}\.js [\d,]+ B', '%s %s B' % (name, format(new_bytes, ','))),
                    (r'[\d,]+ B on disk, [\d,]+ B together',
                     '%s B on disk, %s B together' % (format(bank_bytes, ','), format(total, ','))),
                    (r'[\d,]+ B of that is what', '%s B of that is what' % format(gz, ',')),
                    (r'the [\d.,]+ (?:MB|B) cannot compete', 'the %s B cannot compete' % format(total, ','))]:
        html2, n = re.subn(rx, rep, html2, count=1)
        if n != 1:
            raise SystemExit('STOP: the page comment no longer carries %r' % rx)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    nxt = next_build(ROOT)
    bump_label(ROOT, nxt)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('  label %s' % nxt)

    back = json.loads(open(os.path.join(ROOT, name), encoding='utf-8').read()[len('window.__UGDATA='):])
    bb = {x['id']: x for x in back}
    for rid, row, before, after, txt in plan:
        r = bb[rid]
        ok = r.get('answer') == after and r['options'][after] == txt
        print('  %-14s answer %r -> %r | option reads the payload text: %s' % (rid, before, r.get('answer'), ok))
        if not ok:
            raise SystemExit('STOP: %s does not read back as the payload states' % rid)
    print('READ BACK  all %d rows carry the new index and the option the payload names' % len(plan))
    return 0


if __name__ == '__main__':
    sys.exit(main())
