#!/usr/bin/env python3
"""Fold an additions class into the served Step 1 chunk.

usage: fold_step1_additions.py <payload> <payload_sha256> <label> [--write]

Additions are the third class: rows that do not exist in the chunk yet. They are appended (or inserted
at a stated position) and the arithmetic is their own - expected final count, added ids named, every
other row byte-identical, registry regenerated from the final rows.

The payload may carry its rows as a list under "additions" with "rows", each row either the bare record
or {"id": ..., "record": {...}, "position": n}. Anything else stops the fold rather than being guessed
at.
"""
import datetime, hashlib, json, os, re, sys, urllib.request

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
    add = p.get('additions')
    if not isinstance(add, dict) or 'rows' not in add:
        raise SystemExit('STOP: no additions class in the payload (keys: %r)' % sorted(p.keys()))
    entries = add['rows']
    print('payload    %s sha %s | %d additions' % (os.path.basename(payload_path), got[:16], len(entries)))

    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    chunk_name = re.search(r'\./(step1-[a-f0-9]+\.js)', idx).group(1)
    reg_name = re.search(r'\./(registry-[a-f0-9]+\.js)', idx).group(1)
    craw = urllib.request.urlopen(SITE + chunk_name).read()
    csha = hashlib.sha256(craw).hexdigest()
    txt = craw.decode('utf-8')
    pre = 'window.__UGDATA='
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    if pre + enc(rows) + txt[j:] != txt:
        raise SystemExit('STOP: re-serialising the parsed rows does not reproduce the served bytes')
    print('chunk      %s, %d rows, sha %s' % (chunk_name, len(rows), csha[:16]))

    ids = {r['id'] for r in rows}
    new_rows = []
    for e in entries:
        rec = e.get('record') if isinstance(e, dict) and 'record' in e else e
        if not isinstance(rec, dict) or 'id' not in rec:
            raise SystemExit('STOP: an addition is not a record: %r' % str(e)[:120])
        if rec['id'] in ids:
            raise SystemExit('STOP: %s already exists in the served chunk' % rec['id'])
        ids.add(rec['id'])
        new_rows.append((e.get('position') if isinstance(e, dict) else None, rec))
    print('guards     %d additions, none of them already in the chunk' % len(new_rows))

    before = {r['id']: norm(r) for r in rows}
    out_rows = list(rows)
    for pos, rec in sorted([x for x in new_rows if isinstance(x[0], int)], key=lambda x: -x[0]):
        out_rows.insert(pos, rec)
    for pos, rec in new_rows:
        if not isinstance(pos, int):
            out_rows.append(rec)
    if len(out_rows) != len(rows) + len(new_rows):
        raise SystemExit('STOP: row count is not the sum of the parts')
    want = p.get('expected_final_item_count') or (add or {}).get('expected_final_item_count')
    if want is not None and len(out_rows) != int(want):
        raise SystemExit('STOP: final count %d, payload expects %s' % (len(out_rows), want))
    untouched = sum(1 for r in out_rows if r['id'] in before and norm(r) == before[r['id']])
    print('contained  %d rows added, %d original rows byte-identical, final %d'
          % (len(new_rows), untouched, len(out_rows)))
    if untouched != len(rows):
        raise SystemExit('STOP: %d of %d original rows are not byte-identical' % (len(rows) - untouched, len(rows)))

    new_bytes = (pre + enc(out_rows) + txt[j:]).encode('utf-8')
    new_name = 'step1-%s.js' % hashlib.md5(new_bytes).hexdigest()[:8]
    reg_served = urllib.request.urlopen(SITE + reg_name).read().decode('utf-8')
    reg_txt, counts = rebuild(out_rows, new_name, reg_served)
    reg_name2 = 'registry-%s.js' % hashlib.sha256(reg_txt.encode()).hexdigest()[:8]
    print('registry   rebuilt from %d rows; total %d; %d chapters' % (len(out_rows), len(out_rows), len(counts)))
    print('chunk out  %s -> %s (%d -> %d B)' % (chunk_name, new_name, len(craw), len(new_bytes)))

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
