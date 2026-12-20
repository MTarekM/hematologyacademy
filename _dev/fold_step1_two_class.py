#!/usr/bin/env python3
"""Fold the two-class Step 1 envelope: five retirements and seven repairs, each with its own arithmetic.

usage: fold_step1_two_class.py <payload> <payload_sha256> <label> [--write]

Retirements are removed by id after the served row is proved to be the payload's own `before` object
(exact JSON, and its sha256 where the payload carries one). Repairs set one field per row entry after
the served value is proved to be the payload's `before` string. The classes are counted separately:
5 retirements, 7 repaired rows over 12 field edits, disjoint ids, 5,601 items at the end, 5,594 rows
byte-identical. The registry is rebuilt from the final rows and its per-chapter counts are compared
with the payload's own after-values before anything is written.
"""
import base64, datetime, hashlib, json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from registry_rebuild import rebuild

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)


def main():
    payload_path, payload_sha, label = sys.argv[1], sys.argv[2], sys.argv[3]
    write = '--write' in sys.argv
    raw = open(payload_path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != payload_sha:
        raise SystemExit('STOP: payload sha %s is not the pinned %s' % (got, payload_sha))
    p = json.loads(raw)
    print('payload    %s sha %s' % (os.path.basename(payload_path), got[:16]))

    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    m = re.search(r'\./(step1-[a-f0-9]+\.js)', idx)
    reg = re.search(r'\./(registry-[a-f0-9]+\.js)', idx)
    chunk_name, reg_name = m.group(1), reg.group(1)
    if chunk_name != p['base']['chunk']:
        raise SystemExit('STOP: served chunk %s is not the payload base %s' % (chunk_name, p['base']['chunk']))
    craw = urllib.request.urlopen(SITE + chunk_name).read()
    csha = hashlib.sha256(craw).hexdigest()
    if csha != p['base']['sha256']:
        raise SystemExit('STOP: served chunk sha %s is not the payload base %s' % (csha[:16], p['base']['sha256'][:16]))
    txt = craw.decode('utf-8')
    pre = 'window.__UGDATA='
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    if pre + enc(rows) + txt[j:] != txt:
        raise SystemExit('STOP: re-serialising the parsed rows does not reproduce the served bytes')
    print('chunk      %s, %d B, %d rows, sha %s' % (chunk_name, len(craw), len(rows), csha[:16]))
    if len(rows) != p['base']['item_count']:
        raise SystemExit('STOP: served chunk has %d rows, the payload base says %d' % (len(rows), p['base']['item_count']))

    by = {r['id']: r for r in rows}
    ret, rep = p['retirements'], p['repairs']
    overlap = set(ret['named_ids']) & {x['id'] for x in rep['rows']}
    if overlap:
        raise SystemExit('STOP: ids in both classes: %r' % sorted(overlap))
    print('classes    %d retirements, %d repairs over %d field edits, disjoint ids'
          % (len(ret['rows']), len({x['id'] for x in rep['rows']}), len(rep['rows'])))

    bad = []
    for r in ret['rows']:
        cur = by.get(r['id'])
        if cur is None:
            bad.append((r['id'], 'not in the served chunk'))
            continue
        if norm(cur) != norm(r['before']):
            bad.append((r['id'], 'served row is not the payload before object'))
            continue
        if 'before_record_sha256' in r:
            h = hashlib.sha256(enc(cur).encode()).hexdigest()
            if h != r['before_record_sha256']:
                bad.append((r['id'], 'before record sha %s != %s' % (h[:16], r['before_record_sha256'][:16])))
    for x in rep['rows']:
        cur = by.get(x['id'])
        if cur is None:
            bad.append((x['id'], 'not in the served chunk'))
        elif cur.get(x['field']) != x['before']:
            bad.append((x['id'], '%s does not match the payload before' % x['field']))
    if bad:
        raise SystemExit('STOP: %d guard failure(s): %r' % (len(bad), bad[:6]))
    print('guards     %d retirement rows match their full before object; %d repair rows match their before field'
          % (len(ret['rows']), len(rep['rows'])))

    retire_ids = [r['id'] for r in ret['rows']]
    rows = [r for r in rows if r['id'] not in set(retire_ids)]
    by = {r['id']: r for r in rows}
    for x in rep['rows']:
        by[x['id']][x['field']] = x['after']

    if len(rows) != int(p['expected_final_item_count']):
        raise SystemExit('STOP: final count %d, payload expects %s' % (len(rows), p['expected_final_item_count']))
    untouched = sum(1 for r in rows if r['id'] not in {x['id'] for x in rep['rows']})
    print('contained  %d rows removed by id, %d rows carry the %d field edits, %d rows untouched'
          % (len(retire_ids), len({x['id'] for x in rep['rows']}), len(rep['rows']), untouched))
    if untouched != p['shared_containment']['other_rows_byte_identical']:
        raise SystemExit('STOP: %d untouched rows, payload says %d' % (untouched, p['shared_containment']['other_rows_byte_identical']))

    new_txt = pre + enc(rows) + txt[j:]
    new_bytes = new_txt.encode('utf-8')
    new_name = 'step1-%s.js' % hashlib.md5(new_bytes).hexdigest()[:8]

    reg_served = urllib.request.urlopen(SITE + reg_name).read().decode('utf-8')
    reg_txt, counts = rebuild(rows, new_name, reg_served)
    want = p['registry']
    if len(rows) != want['expected_total']:
        raise SystemExit('STOP: registry expected total %d, rows are %d' % (want['expected_total'], len(rows)))
    wrong = [(c, counts.get(c), v['after']) for c, v in want['chapter_counts'].items() if counts.get(c) != v['after']]
    if wrong:
        raise SystemExit('STOP: chapter counts disagree with the payload: %r' % wrong[:5])
    print('registry   rebuilt from %d rows; all %d chapter counts match the payload; total %d'
          % (len(rows), len(want['chapter_counts']), len(rows)))
    reg_name2 = 'registry-%s.js' % hashlib.sha256(reg_txt.encode()).hexdigest()[:8]
    print('chunk out  %s -> %s (%d -> %d B)' % (chunk_name, new_name, len(craw), len(new_bytes)))
    print('registry   %s -> %s' % (reg_name, reg_name2))

    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    idx2 = idx.replace('./' + chunk_name, './' + new_name).replace('./' + reg_name, './' + reg_name2)
    idx2 = idx2.replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or chunk_name in idx2:
        raise SystemExit('STOP: index repoint did not land cleanly')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0

    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, new_name), 'wb').write(new_bytes)
    open(os.path.join(ROOT, reg_name2), 'w', encoding='utf-8').write(reg_txt)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    for q in (new_name, reg_name2):
        if q not in b['emitted']:
            b['emitted'].append(q)
    b['sha256'][new_name] = hashlib.sha256(new_bytes).hexdigest()
    b['sha256'][reg_name2] = hashlib.sha256(reg_txt.encode()).hexdigest()
    for q in (chunk_name, reg_name):
        if q not in b['retainedModules']:
            b['retainedModules'].append(q)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, %s, index.html, sw.js, build.json, version.json' % (new_name, reg_name2))
    print('chunk sha  %s' % hashlib.sha256(new_bytes).hexdigest())
    return 0


if __name__ == '__main__':
    sys.exit(main())
