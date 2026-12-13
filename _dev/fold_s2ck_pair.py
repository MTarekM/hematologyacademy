#!/usr/bin/env python3
"""z457: fold the corrected re-key pair (753 note re-keys + 26 pass-2 rows) onto the pre-strip-served base.

usage: fold_s2ck_pair.py <label> <write|dry> <baseName> <payload:sha> ...

The superseded 767-row re-key was applied at z456; this pair replaces it and is built from the base chunk
2279a694, not from the z456 output, so every before-text is checked against the bytes it was cut against.

Containment, every field named: ids in the union, ids that changed, set equality both ways, the ONLY fields
that differ anywhere in the file are options and distractors, answer identical on every row, every row
outside the union byte-identical, item count unchanged.
"""
import datetime, hashlib, json, os, re, sys, urllib.request

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)
ALLOWED = {'options', 'distractors', 'explanation'}


def load_base(name):
    raw = urllib.request.urlopen(SITE + name).read()
    txt = raw.decode('utf-8')
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    pre, post = txt[:i], txt[j:]
    if pre + enc(rows) + post != txt:
        raise SystemExit('STOP: re-serialising the base rows does not reproduce the base bytes')
    return raw, rows, pre, post


def note_align(rows):
    """Per row with a non-empty distractors string: CLEAN when every option other than the answer key
    appears verbatim inside that string, MISSING when at least one does not. Rows with no distractors
    are counted apart and never folded into either figure."""
    clean = missing = none = 0
    for r in rows:
        d = r.get('distractors') or ''
        opts = r.get('options') or []
        if not d.strip() or not opts:
            none += 1
            continue
        a = r.get('answer')
        keys = [o for k, o in enumerate(opts) if k != a]
        if all((o + ': ') in d for o in keys):
            clean += 1
        else:
            missing += 1
    return clean, missing, none


def main():
    label, mode, base_name = sys.argv[1], sys.argv[2], sys.argv[3]
    pairs = [(p.split(':')[0], p.split(':')[1]) for p in sys.argv[4:]]
    if base_name == 'served':
        idx0 = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
        base_name = re.search(r'\./(s2data-[a-f0-9]+\.js)', idx0).group(1)
        print('base       resolved from the served index')
    braw, rows, pre, post = load_base(base_name)
    bsha = hashlib.sha256(braw).hexdigest()
    by = {r['id']: r for r in rows}
    print('base       %s, %d rows, sha256 %s' % (base_name, len(rows), bsha))
    print('align base CLEAN %d / MISSING %d / no-distractors %d' % note_align(rows))

    before = {r['id']: norm(r) for r in rows}
    answers = {r['id']: norm(r.get('answer')) for r in rows}
    union = set()
    nrows = 0
    for path, want in pairs:
        raw = open(path, 'rb').read()
        got = hashlib.sha256(raw).hexdigest()
        if got != want:
            raise SystemExit('STOP: %s sha %s is not the pinned %s' % (path, got, want))
        d = json.loads(raw)
        ch = d['rows'] if 'rows' in d else d
        nrows += len(ch)
        print('payload    %s: %d rows, sha %s, kind %r' % (os.path.basename(path), len(ch), got[:16], d.get('kind') if isinstance(d, dict) else None))
        for c in ch:
            r = by.get(c['id'])
            if r is None:
                raise SystemExit('STOP: %s not in the base' % c['id'])
            if c['id'] in union:
                raise SystemExit('STOP: %s appears in more than one payload' % c['id'])
            b, a = c['before'], c['after']
            if isinstance(b, dict):
                if set(b) != set(a):
                    raise SystemExit('STOP: %s before/after name different fields' % c['id'])
                extra = set(b) - ALLOWED
                if extra:
                    raise SystemExit('STOP: %s touches %r' % (c['id'], sorted(extra)))
                moved = 0
                for f, v in b.items():
                    if norm(r.get(f)) != norm(v):
                        raise SystemExit('STOP: %s %s no longer matches its before text' % (c['id'], f))
                    if norm(v) == norm(a[f]):
                        continue
                    r[f] = a[f]
                    moved += 1
                if moved == 0:
                    raise SystemExit('STOP: %s moves no field at all' % c['id'])
            else:
                f = c['field']
                if f not in ALLOWED:
                    raise SystemExit('STOP: %s touches field %r' % (c['id'], f))
                if norm(r.get(f)) != norm(b):
                    raise SystemExit('STOP: %s %s no longer matches its before text' % (c['id'], f))
                if norm(b) == norm(a):
                    raise SystemExit('STOP: %s after equals before' % (c['id']))
                r[f] = a
            union.add(c['id'])

    changed, fields = [], set()
    for r in rows:
        old = json.loads(before[r['id']])
        fs = sorted(k for k in set(r) | set(old) if norm(r.get(k)) != norm(old.get(k)))
        if fs:
            changed.append(r['id'])
            fields.update(fs)
    if set(changed) != union:
        raise SystemExit('STOP: changed %d ids vs union %d; outside %r; unchanged inside %r'
                         % (len(changed), len(union), sorted(set(changed) - union)[:5], sorted(union - set(changed))[:5]))
    if not fields <= ALLOWED:
        raise SystemExit('STOP: fields that changed are %r' % sorted(fields))
    if any(norm(by[i_].get('answer')) != answers[i_] for i_ in union):
        raise SystemExit('STOP: an answer index moved')
    if len(rows) != len(before):
        raise SystemExit('STOP: item count changed')
    print('contained  payload rows %d; ids in the union %d; ids that changed %d; set equality both ways; '
          'fields that differ anywhere in the file: %s; answer identical on all %d; %d rows byte-identical; '
          'item count unchanged at %d' % (nrows, len(union), len(changed), ' + '.join(sorted(fields)).upper(),
                                          len(rows), len(rows) - len(changed), len(rows)))
    print('align out  CLEAN %d / MISSING %d / no-distractors %d' % note_align(rows))

    new_bytes = (pre + enc(rows) + post).encode('utf-8')
    new_name = 's2data-%s.js' % hashlib.sha256(new_bytes).hexdigest()[:16]
    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    cur = re.findall(r'\./(s2data-[a-f0-9]+\.js)', idx)
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    if len(set(cur)) != 1:
        raise SystemExit('STOP: the served index names %r' % sorted(set(cur)))
    idx2 = idx.replace('./' + cur[0], './' + new_name).replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or cur[0] in idx2 or old_label in idx2:
        raise SystemExit('STOP: index repoint did not land cleanly')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('chunk out  %s -> %s (%d -> %d B), sha256 %s' % (cur[0], new_name, len(braw), len(new_bytes), hashlib.sha256(new_bytes).hexdigest()))
    print('label      %s -> %s' % (old_label, label))
    if mode != 'write':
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
    for m in (base_name, cur[0]):
        if m not in b['retainedModules']:
            b['retainedModules'].append(m)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, index.html, sw.js, build.json, version.json' % new_name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
