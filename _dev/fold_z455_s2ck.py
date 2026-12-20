#!/usr/bin/env python3
"""Compose the Step 2 CK option-strip deltas onto the served base and publish one chunk.

usage: fold_z455_s2ck.py <label> [--write]

Every delta must name base 8bf7944c. The union check is the containment test: every id in the union
changes, no id outside it changes by a byte, and no row's answer index moves.
"""
import datetime, hashlib, json, os, re, sys, urllib.request

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
BASE = '8bf7944c'
FILES = {
 'eth': 's2ck-eth-option-strip-delta-2026-12-13-0fc28992.json',
 'epi': 's2ck-ep-option-strip-delta-2026-12-13-5388da7b.json',
 'id':  's2ck-id-option-strip-delta-2026-12-13-1ab54edd.json',
 'cv':  's2ck-cv-option-strip-delta-2026-12-13-b8b58a21.json',
 'endo':'s2ck-endo-option-strip-delta-2026-12-13-f14a4810.json',
 'he':  's2ck-he-option-strip-delta-2026-12-13-bf21690d.json',
 'ren': 's2ck-ren-option-strip-delta-2026-12-13-abf93ff9.json',
 'em':  's2ck-em-option-strip-delta-2026-12-13-2f40f0ea.json',
 'de':  's2ck-de-option-strip-delta-2026-12-13-75412180.json',
 'pulm':'s2ck-pulm-option-strip-delta-2026-12-13-8eca55cd.json',
 'gi':  's2ck-gi-option-strip-delta-2026-12-13-b9413e1a.json',
 'neuro':'s2ck-neuro-option-strip-delta-2026-12-13-3bf8531c.json',
 'msk': 's2ck-msk-option-strip-delta-2026-12-13-038c4b3f.json',
 'gyn': 's2ck-gyn-option-strip-delta-2026-12-13-70ab8d22.json',
 'obs': 's2ck-obs-option-strip-delta-2026-12-13-ba51201c.json',
 'ped': 's2ck-ped-option-strip-delta-2026-12-13-424c3f20.json',
 'psy': 's2ck-psy-option-strip-delta-2026-12-13-39ec485e.json',
 'auth':'s2ck-eth-authored-8-delta-2026-12-13-af438f4b.json',
}
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)


def main():
    label = sys.argv[1]
    write = '--write' in sys.argv
    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    chunk_name = re.search(r'\./(s2data-[a-f0-9]+\.js)', idx).group(1)
    if BASE not in chunk_name:
        raise SystemExit('STOP: served s2data is %s, not the %s base the deltas name' % (chunk_name, BASE))
    craw = urllib.request.urlopen(SITE + chunk_name).read()
    txt = craw.decode('utf-8')
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    pre, post = txt[:i], txt[j:]
    if pre + enc(rows) + post != txt:
        raise SystemExit('STOP: re-serialising the served rows does not reproduce the served bytes')
    by = {r['id']: r for r in rows}
    print('chunk      %s, %d rows, sha %s' % (chunk_name, len(rows), hashlib.sha256(craw).hexdigest()[:16]))

    before = {r['id']: norm(r) for r in rows}
    answers = {r['id']: norm(r.get('answer')) for r in rows}
    union, per = set(), {}
    for name, fn in FILES.items():
        d = json.load(open(os.path.join('/downloads', fn), encoding='utf-8'))
        if BASE not in str(d.get('base', BASE)):
            raise SystemExit('STOP: %s names base %r' % (fn, d.get('base')))
        ch = d['rows']
        ids = [c['id'] for c in ch]
        if len(set(ids)) != len(ids):
            raise SystemExit('STOP: %s carries duplicate ids' % fn)
        dup = set(ids) & union
        if dup:
            raise SystemExit('STOP: %s overlaps another delta on %r' % (fn, sorted(dup)[:5]))
        union |= set(ids)
        per[name] = len(ch)
        for c in ch:
            r = by.get(c['id'])
            if r is None:
                raise SystemExit('STOP: %s not in the served chunk' % c['id'])
            if norm(r.get(c['field'])) != norm(c['before']):
                raise SystemExit('STOP: %s field %s no longer matches its before text' % (c['id'], c['field']))
            r[c['field']] = c['after']
    print('classes    %d files, %d rows: %s' % (len(FILES), len(union),
          ', '.join('%s %d' % (k, v) for k, v in sorted(per.items(), key=lambda x: -x[1]))))

    changed = []
    for r in rows:
        old = json.loads(before[r['id']])
        f = sorted(k for k in set(r) | set(old) if norm(r.get(k)) != norm(old.get(k)))
        if f:
            changed.append((r['id'], f))
    cset = {i_ for i_, _ in changed}
    if cset != union:
        raise SystemExit('STOP: changed ids %d, union %d; outside the union: %r; in the union but unchanged: %r'
                         % (len(cset), len(union), sorted(cset - union)[:5], sorted(union - cset)[:5]))
    moved = [i_ for i_ in union if norm(by[i_].get('answer')) != answers[i_]]
    if moved:
        raise SystemExit('STOP: answer index moved on %r' % moved[:5])
    fields = sorted({f for _, fs in changed for f in fs})
    if len(rows) != len(before):
        raise SystemExit('STOP: row count changed')
    print('contained  %d ids in the union, %d changed, %d rows byte-identical, fields %r, answer index unchanged on all %d'
          % (len(union), len(changed), len(rows) - len(changed), fields, len(rows)))

    new_bytes = (pre + enc(rows) + post).encode('utf-8')
    new_name = 's2data-%s.js' % hashlib.sha256(new_bytes).hexdigest()[:16]
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    idx2 = idx.replace('./' + chunk_name, './' + new_name).replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or chunk_name in idx2:
        raise SystemExit('STOP: index repoint did not land cleanly')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('chunk out  %s -> %s (%d -> %d B)' % (chunk_name, new_name, len(craw), len(new_bytes)))
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, new_name), 'wb').write(new_bytes)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    if new_name not in b['emitted']:
        b['emitted'].append(new_name)
    b['sha256'][new_name] = hashlib.sha256(new_bytes).hexdigest()
    if chunk_name not in b['retainedModules']:
        b['retainedModules'].append(chunk_name)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, index.html, sw.js, build.json, version.json' % new_name)
    print('chunk sha  %s' % hashlib.sha256(new_bytes).hexdigest())
    return 0


if __name__ == '__main__':
    sys.exit(main())
