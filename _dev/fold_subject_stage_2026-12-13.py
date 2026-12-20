#!/usr/bin/env python3
"""Fold one subject-mapping stage into the served Step 1 chunk.

usage: fold_subject_stage_2026-12-13.py <payload> <payload_sha256> <label> [--write]

The payload carries patches of the shape {id, before:{faS,faL,faC,faH}, after:{faS,faL,faC,faH}}.
before[k] is {"present": false} when the field must currently be empty, or {"present": true, "value": v}
when it must currently equal v. Every guard is checked against the SERVED bytes, and the fold refuses
rather than forces.

Gates, in order, all before anything is written:
  the payload hashes to the pinned sha;
  the served chunk is the one the payload was cut against (name and sha256);
  re-serialising the parsed rows reproduces the served bytes exactly;
  every patch's before matches the served row;
  the Other count before the fold equals the payload's own before-value;
  after the fold exactly the patch rows differ, by faS/faL/faC/faH alone, and Other equals the
  payload's projection.

Writes a new content-addressed chunk (md5[:8], which is how every step1 chunk on this site is named),
regenerates the registry with the new bank name, repoints index.html, bumps the label, sw.js BUILD,
version.json and build.json.
"""
import hashlib, json, os, re, sys, urllib.request, datetime

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
F = ('faS', 'faL', 'faC', 'faH')
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def empty(v):
    return v in (None, '', False)


def main():
    payload_path, payload_sha, label = sys.argv[1], sys.argv[2], sys.argv[3]
    write = '--write' in sys.argv

    raw = open(payload_path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != payload_sha:
        raise SystemExit('STOP: payload sha %s does not match the pinned %s' % (got, payload_sha))
    p = json.loads(raw)
    print('payload    %s sha %s' % (os.path.basename(payload_path), got[:16]))

    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    m = re.search(r'\./(step1-[a-f0-9]+\.js)', idx)
    reg = re.search(r'\./(registry-[a-f0-9]+\.js)', idx)
    if not m or not reg:
        raise SystemExit('STOP: index.html does not name a step1 chunk and a registry')
    chunk_name, reg_name = m.group(1), reg.group(1)
    recut = '--recut' in sys.argv
    if chunk_name != p['base']['chunk']:
        if not recut:
            raise SystemExit('STOP: served chunk is %s, payload was cut against %s (pass --recut only '
                             'when the guards and the Other before-value prove it is safe)'
                             % (chunk_name, p['base']['chunk']))
        print('recut      served chunk is %s, payload was cut against %s; the guards below carry the proof'
              % (chunk_name, p['base']['chunk']))
    craw = urllib.request.urlopen(SITE + chunk_name).read()
    csha = hashlib.sha256(craw).hexdigest()
    if csha != p['base']['chunk_sha256'] and not recut:
        raise SystemExit('STOP: served chunk sha %s is not the payload base %s'
                         % (csha, p['base']['chunk_sha256']))
    if csha != p['base']['chunk_sha256']:
        print('recut      served sha %s differs from the payload base sha %s' % (csha[:16], p['base']['chunk_sha256'][:16]))
    print('chunk      %s, %d B, sha %s' % (chunk_name, len(craw), csha[:16]))

    txt = craw.decode('utf-8')
    pre = 'window.__UGDATA='
    if not txt.startswith(pre):
        raise SystemExit('STOP: the chunk does not start with %r' % pre)
    i = txt.find('[')
    j = txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    if pre + enc(rows) + txt[j:] != txt:
        raise SystemExit('STOP: re-serialising the parsed rows does not reproduce the served bytes')
    print('roundtrip  %d rows; re-serialising reproduces the served bytes exactly' % len(rows))

    by = {r['id']: r for r in rows}
    patches = [q for b in p['batches'] for q in b['patches']]
    print('patches    %d across %d batches' % (len(patches), len(p['batches'])))
    bad = []
    for q in patches:
        r = by.get(q['id'])
        if r is None:
            bad.append((q['id'], 'not in the served chunk'))
            continue
        for k in F:
            b = q['before'].get(k)
            if b is None:
                continue
            cur = r.get(k)
            if b.get('present') is False:
                if not empty(cur):
                    bad.append((q['id'], '%s is %r, before says absent' % (k, cur)))
            elif 'value' in b and cur != b['value']:
                bad.append((q['id'], '%s is %r, before says %r' % (k, cur, b['value'])))
    if bad:
        raise SystemExit('STOP: %d before-guard failure(s): %r' % (len(bad), bad[:6]))
    print('guards     %d of %d patches: every before field matches the served row'
          % (len(patches), len(patches)))

    other_before = sum(1 for r in rows if empty(r.get('faS')))
    want_before = p.get('totals', {}).get('other_before', p.get('before', {}).get('other'))
    want_after = p.get('totals', {}).get('other_after_projected', p.get('projection', {}).get('other'))
    print('other      served %d | payload says %r -> %r' % (other_before, want_before, want_after))
    if want_before is not None and other_before != want_before:
        raise SystemExit('STOP: Other is %d on the served chunk, the payload projects from %d'
                         % (other_before, want_before))

    before_rows = {r['id']: json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows}
    for q in patches:
        r = by[q['id']]
        for k in F:
            if k in q['after']:
                r[k] = q['after'][k]

    changed = [(r['id'], sorted({k for k in F if json.dumps(r.get(k), ensure_ascii=False, sort_keys=True)
                                 != json.loads(before_rows[r['id']]).get(k, 'MISSING') and True}))
               for r in rows if json.dumps(r, ensure_ascii=False, sort_keys=True) != before_rows[r['id']]]
    # field-level containment
    diff = []
    for r in rows:
        old = json.loads(before_rows[r['id']])
        fields = sorted({k for k in set(r) | set(old) if json.dumps(r.get(k), ensure_ascii=False, sort_keys=True)
                         != json.dumps(old.get(k), ensure_ascii=False, sort_keys=True)})
        if fields:
            diff.append((r['id'], fields))
    stray = [(i, f) for i, f in diff if set(f) - set(F)]
    if stray:
        raise SystemExit('STOP: fields outside the four moved: %r' % stray[:5])
    if len(diff) != len(patches):
        raise SystemExit('STOP: %d rows differ, %d patches' % (len(diff), len(patches)))
    other_after = sum(1 for r in rows if empty(r.get('faS')))
    print('contained  %d rows differ, fields %s only' % (len(diff), sorted({f for _, fs in diff for f in fs})))
    print('other      %d -> %d' % (other_before, other_after))
    if want_after is not None and other_after != want_after:
        raise SystemExit('STOP: Other landed at %d, the payload projects %d' % (other_after, want_after))

    new_txt = pre + enc(rows) + txt[j:]
    new_bytes = new_txt.encode('utf-8')
    new_name = 'step1-%s.js' % hashlib.md5(new_bytes).hexdigest()[:8]
    print('chunk out  %s -> %s (%d -> %d B)' % (chunk_name, new_name, len(craw), len(new_bytes)))

    reg_raw = urllib.request.urlopen(SITE + reg_name).read()
    reg_txt = reg_raw.decode('utf-8')
    rpre = 'window.__REGISTRY='
    if not reg_txt.startswith(rpre):
        raise SystemExit('STOP: the registry does not start with %r' % rpre)
    reg_obj, reg_end = json.JSONDecoder().raw_decode(reg_txt[len(rpre):])
    reg_tail = reg_txt[len(rpre) + reg_end:]
    if rpre + enc(reg_obj) + reg_tail != reg_txt:
        raise SystemExit('STOP: re-serialising the registry does not reproduce the served bytes')
    if reg_obj['banks']['ug']['bank'] != chunk_name:
        raise SystemExit('STOP: the registry names %s, not the served %s'
                         % (reg_obj['banks']['ug']['bank'], chunk_name))
    reg_obj['banks']['ug']['bank'] = new_name
    reg_txt2 = rpre + enc(reg_obj) + reg_tail
    reg_name2 = 'registry-%s.js' % hashlib.sha256(reg_txt2.encode()).hexdigest()[:8]
    print('registry   %s -> %s (bank name repointed, counts untouched)' % (reg_name, reg_name2))

    idx2 = idx.replace('./' + chunk_name, './' + new_name).replace('./' + reg_name, './' + reg_name2)
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    if idx2.count('content="%s"' % old_label) != 1:
        raise SystemExit('STOP: ha-build is not %s exactly once' % old_label)
    idx2 = idx2.replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or idx2.count('./' + reg_name2) != 1 or chunk_name in idx2:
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
    open(os.path.join(ROOT, reg_name2), 'w', encoding='utf-8').write(reg_txt2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    for q in (new_name, reg_name2):
        if q not in b['emitted']:
            b['emitted'].append(q)
    b['sha256'][new_name] = hashlib.sha256(new_bytes).hexdigest()
    b['sha256'][reg_name2] = hashlib.sha256(reg_txt2.encode()).hexdigest()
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
