#!/usr/bin/env python3
"""z456: re-key the distractors field on 767 Step 2 CK rows so the notes point at the served option text.

usage: fold_s2ck_rekey.py <payload.json> <sha256> <label> [--write]

Containment, with every field named: exactly the payload's 767 ids change, the ONLY field that differs
anywhere in the file is distractors, options and answer are untouched on every row, the item count is
unchanged, and every other row is byte-identical.
"""
import datetime, hashlib, json, os, re, sys, urllib.request

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)


def main():
    path, want, label = sys.argv[1], sys.argv[2], sys.argv[3]
    write = '--write' in sys.argv
    raw = open(path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        raise SystemExit('STOP: payload sha %s is not the pinned %s' % (got, want))
    d = json.loads(raw)
    ch = d['rows'] if 'rows' in d else d
    print('payload    %d rows, sha %s, kind %r' % (len(ch), got[:16], d.get('kind') if isinstance(d, dict) else None))
    if {c['field'] for c in ch} != {'distractors'}:
        raise SystemExit('STOP: the payload touches fields other than distractors')

    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    name = re.search(r'\./(s2data-[a-f0-9]+\.js)', idx).group(1)
    craw = urllib.request.urlopen(SITE + name).read()
    txt = craw.decode('utf-8')
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    pre, post = txt[:i], txt[j:]
    if pre + enc(rows) + post != txt:
        raise SystemExit('STOP: re-serialising the served rows does not reproduce the served bytes')
    by = {r['id']: r for r in rows}
    print('chunk      %s, %d rows, sha %s' % (name, len(rows), hashlib.sha256(craw).hexdigest()[:16]))

    before = {r['id']: norm(r) for r in rows}
    answers = {r['id']: norm(r.get('answer')) for r in rows}
    opts = {r['id']: norm(r.get('options')) for r in rows}
    union = set()
    for c in ch:
        r = by.get(c['id'])
        if r is None:
            raise SystemExit('STOP: %s not in the served chunk' % c['id'])
        if norm(r.get('distractors')) != norm(c['before']):
            raise SystemExit('STOP: %s distractors no longer match the before text' % c['id'])
        if norm(c['before']) == norm(c['after']):
            raise SystemExit('STOP: %s after equals before' % c['id'])
        r['distractors'] = c['after']
        union.add(c['id'])

    changed = []
    for r in rows:
        old = json.loads(before[r['id']])
        f = sorted(k for k in set(r) | set(old) if norm(r.get(k)) != norm(old.get(k)))
        if f:
            changed.append((r['id'], f))
    cset = {i_ for i_, _ in changed}
    if cset != union:
        raise SystemExit('STOP: changed %d ids, union %d; outside %r; unchanged inside %r'
                         % (len(cset), len(union), sorted(cset - union)[:5], sorted(union - cset)[:5]))
    fields = {f for _, fs in changed for f in fs}
    if fields != {'distractors'}:
        raise SystemExit('STOP: fields that changed are %r, not distractors alone' % sorted(fields))
    if any(norm(by[i_].get('answer')) != answers[i_] for i_ in union):
        raise SystemExit('STOP: an answer index moved')
    if any(norm(by[i_].get('options')) != opts[i_] for i_ in union):
        raise SystemExit('STOP: an options array moved')
    if len(rows) != len(before):
        raise SystemExit('STOP: item count changed')
    print('contained  %d ids in the union, %d changed, %d rows byte-identical, only distractors differs, '
          'options and answer untouched, count %d unchanged'
          % (len(union), len(changed), len(rows) - len(changed), len(rows)))

    new_bytes = (pre + enc(rows) + post).encode('utf-8')
    new_name = 's2data-%s.js' % hashlib.sha256(new_bytes).hexdigest()[:16]
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    idx2 = idx.replace('./' + name, './' + new_name).replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or name in idx2:
        raise SystemExit('STOP: index repoint did not land cleanly')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('chunk out  %s -> %s (%d -> %d B)' % (name, new_name, len(craw), len(new_bytes)))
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
    if name not in b['retainedModules']:
        b['retainedModules'].append(name)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, index.html, sw.js, build.json, version.json' % new_name)
    print('chunk sha  %s' % hashlib.sha256(new_bytes).hexdigest())
    return 0


if __name__ == '__main__':
    sys.exit(main())
