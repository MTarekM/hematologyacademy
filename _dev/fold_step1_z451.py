#!/usr/bin/env python3
"""One Step 1 publish, three classes, each verified separately.

usage: fold_step1_z451.py <repair.json> <repair_sha> <block77.json> <block77_sha> <label> [--write]

Class A  already landed: s1-pat-4337..4344 present in the served chunk.
Class B  row-level additions: s1-pat-4390, s1-pat-4391 (19-field chunk-shape rows), appended.
Class C  field-level edits: s1-pat-4342 explanation only; s1-pat-4343 source_page, explanation, option_notes[0].
         A repair writes only the fields it carries and keeps every other field on the row.

Guards: payload shas; the served chunk re-serialises to its own bytes; the additions' ids are absent;
the additions carry the full 19-field shape; each edit's changed-field set is exactly the expected one;
every other row byte-identical; final count is old + 2; the rebuilt registry reconciles chapter by chapter.
"""
import datetime, hashlib, json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from registry_rebuild import rebuild

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)
LANDED = ['s1-pat-%d' % n for n in range(4337, 4345)]
EXPECT = {'s1-pat-4342': {'explanation'},
          's1-pat-4343': {'source_page', 'explanation', 'option_notes'}}
SHAPE19 = {'ak', 'answer', 'ask', 'ch', 'chapter', 'distractors', 'explanation', 'faC', 'faH', 'faL',
           'faS', 'id', 'option_notes', 'options', 'sec', 'source_page', 'stem', 'step', 'topic'}


def load(path, want, what):
    raw = open(path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        raise SystemExit('STOP: %s sha %s is not the pinned %s' % (what, got, want))
    d = json.loads(raw)
    items = d['items'] if isinstance(d, dict) and 'items' in d else d
    print('payload    %-14s sha %s | %d item(s)' % (what, got[:16], len(items)))
    return items


def main():
    rp, rsha, bp, bsha, label = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
    write = '--write' in sys.argv
    edits = load(rp, rsha, 'repair')
    adds = load(bp, bsha, 'block77')
    if sorted(e['id'] for e in edits) != ['s1-pat-4342', 's1-pat-4343']:
        raise SystemExit('STOP: the repair does not cover exactly 4342 and 4343: %r' % [e['id'] for e in edits])
    if sorted(a['id'] for a in adds) != ['s1-pat-4390', 's1-pat-4391']:
        raise SystemExit('STOP: block77 does not cover exactly 4390 and 4391: %r' % [a['id'] for a in adds])

    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    chunk_name = re.search(r'\./(step1-[a-f0-9]+\.js)', idx).group(1)
    reg_name = re.search(r'\./(registry-[a-f0-9]+\.js)', idx).group(1)
    craw = urllib.request.urlopen(SITE + chunk_name).read()
    txt = craw.decode('utf-8')
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    pre = 'window.__UGDATA='
    if pre + enc(rows) + txt[j:] != txt:
        raise SystemExit('STOP: re-serialising the parsed rows does not reproduce the served bytes')
    print('chunk      %s, %d rows, sha %s' % (chunk_name, len(rows), hashlib.sha256(craw).hexdigest()[:16]))
    by = {r['id']: r for r in rows}
    if len(by) != len(rows):
        raise SystemExit('STOP: the served chunk carries duplicate ids')

    # class A
    miss = [x for x in LANDED if x not in by]
    if miss:
        raise SystemExit('STOP: class A, the eight already landed, are not all present: %r' % miss)
    print('class A    %d of %d already landed and present' % (len(LANDED), len(LANDED)))

    # class B guards
    for a in adds:
        if a['id'] in by:
            raise SystemExit('STOP: %s already exists in the served chunk' % a['id'])
        if set(a) != SHAPE19:
            raise SystemExit('STOP: %s does not carry the 19-field shape: %r' % (a['id'], sorted(set(a) ^ SHAPE19)))
        if a['ak'] != 'aq' + a['id']:
            raise SystemExit('STOP: %s carries ak %r, not its own id' % (a['id'], a['ak']))
    print('class B    %d additions, ids absent, 19 fields each, ak is the row\'s own id' % len(adds))

    # class C guards, then write the edits field by field
    before = {r['id']: norm(r) for r in rows}
    for e in edits:
        cur = by[e['id']]
        shape = sorted(k for k in e if k not in cur)
        if shape:
            print('           %s carries %s, which the served row does not have: a shape difference, '
                  'not written by a content repair' % (e['id'], ', '.join('%s=%r' % (k, e[k]) for k in shape)))
        diff = sorted(k for k in e if k in cur and norm(e[k]) != norm(cur.get(k)))
        if set(diff) != EXPECT[e['id']]:
            raise SystemExit('STOP: %s would change %r, expected %r' % (e['id'], diff, sorted(EXPECT[e['id']])))
        if e['id'] == 's1-pat-4343':
            old_n, new_n = cur.get('option_notes'), e['option_notes']
            if not isinstance(old_n, list) or len(old_n) != len(new_n):
                raise SystemExit('STOP: 4343 option_notes are not the same length before and after')
            if any(norm(old_n[k]) != norm(new_n[k]) for k in range(1, len(new_n))):
                raise SystemExit('STOP: 4343 changes an option note other than note[0]')
        for k in diff:
            by[e['id']][k] = e[k]
        print('class C    %s changed %s' % (e['id'], ', '.join(diff)))

    # containment, the two classes kept apart
    edited = []
    for r in rows:
        old = json.loads(before[r['id']])
        f = sorted(k for k in set(r) | set(old) if norm(r.get(k)) != norm(old.get(k)))
        if f:
            edited.append((r['id'], f))
    if {x for x, _ in edited} != set(EXPECT) or any(set(f) != EXPECT[x] for x, f in edited):
        raise SystemExit('STOP: edits are not the two named rows in their named fields: %r' % edited)
    out_rows = list(rows) + [dict(a) for a in adds]
    untouched = sum(1 for r in out_rows if r['id'] in before and norm(r) == before[r['id']])
    if len(out_rows) != len(rows) + len(adds):
        raise SystemExit('STOP: row count is not the sum of the parts')
    if untouched != len(rows) - len(edited):
        raise SystemExit('STOP: %d of %d unedited rows are not byte-identical'
                         % (len(rows) - len(edited) - untouched, len(rows) - len(edited)))
    print('contained  edits: %d rows changed, fields as named; additions: %d rows appended; '
          '%d rows byte-identical; %d -> %d' % (len(edited), len(adds), untouched, len(rows), len(out_rows)))

    new_bytes = (pre + enc(out_rows) + txt[j:]).encode('utf-8')
    new_name = 'step1-%s.js' % hashlib.md5(new_bytes).hexdigest()[:8]
    reg_served = urllib.request.urlopen(SITE + reg_name).read().decode('utf-8')
    reg_txt, counts = rebuild(out_rows, new_name, reg_served)
    served_counts = json.loads(reg_served[reg_served.find('{'):reg_served.rfind('}') + 1])['banks']['ug']['sections'][0]['modules']
    old_counts = {m['ch']: m['count'] for m in served_counts}
    moved = {ch: (old_counts.get(ch), c) for ch, c in counts.items() if old_counts.get(ch) != c}
    if moved != {'Pathology': (709, 711)}:
        raise SystemExit('STOP: registry moved %r, expected Pathology 709 -> 711 only' % moved)
    reg_name2 = 'registry-%s.js' % hashlib.sha256(reg_txt.encode()).hexdigest()[:8]
    print('registry   rebuilt from %d rows, %d chapters, moved %r' % (len(out_rows), len(counts), moved))
    print('chunk out  %s -> %s (%d -> %d B)' % (chunk_name, new_name, len(craw), len(new_bytes)))

    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    idx2 = idx.replace('./' + chunk_name, './' + new_name).replace('./' + reg_name, './' + reg_name2)
    idx2 = idx2.replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or chunk_name in idx2 or reg_name in idx2:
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
