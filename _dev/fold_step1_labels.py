#!/usr/bin/env python3
"""Fold Step 1 topic (label) rewrites into the student-facing Step 1 chunk.

The Step 1 tab reads window.__UGDATA from step1-*.js, so this chunk IS the artefact a student reads;
there is no encrypted pack behind it. Every row is applied only where the served row's topic is
exactly the payload's before-value; anything else is refused and reported, never reconciled.

usage: fold_step1_labels.py <label> <file> [<file> ...] [--write]
"""
import datetime, glob, hashlib, json, os, re, sys, urllib.request

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True)
EXPECT_ITEMS = 5613


def rows_of(path):
    d = json.load(open(path, encoding='utf-8'))
    for k in ('rows', 'changes', 'items'):
        if isinstance(d, dict) and k in d:
            return d[k], d
    return d, {}


def main():
    label = sys.argv[1]
    files = [a for a in sys.argv[2:] if not a.startswith('--')]
    write = '--write' in sys.argv
    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    name = re.search(r'\./(step1-[a-f0-9]+\.js)', idx).group(1)
    craw = urllib.request.urlopen(SITE + name).read()
    txt = craw.decode('utf-8')
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    pre, post = txt[:i], txt[j:]
    if pre + enc(rows) + post != txt:
        raise SystemExit('STOP: re-serialising the served Step 1 rows does not reproduce the served bytes')
    by = {str(r.get('id')): r for r in rows}
    print('chunk in   %s, %d B, %d items, sha %s' % (name, len(craw), len(rows), hashlib.sha256(craw).hexdigest()[:16]))
    if len(rows) != EXPECT_ITEMS:
        raise SystemExit('STOP: served item count is %d, expected %d' % (len(rows), EXPECT_ITEMS))
    before = {k: norm(v) for k, v in by.items()}

    ledger_path = os.path.join(ROOT, '_dev', 'step1-label-ledger.json')
    ledger = json.load(open(ledger_path, encoding='utf-8')) if os.path.exists(ledger_path) else {'order': [], 'applied': [], 'rulings': []}
    order = ledger['order']
    pos = {b: i for i, b in enumerate(order)}
    won = {}          # id -> name of the latest applied block that covers it
    for entry in ledger['applied']:
        for b in entry['blocks']:
            for i_ in entry['ids']:
                if pos.get(b, -1) >= pos.get(won.get(i_, ''), -1):
                    won[i_] = b
    rulings = {r['id']: r for r in ledger.get('rulings', [])}
    seen = {}
    applied = []
    per = []
    superseded = []
    refused = {}
    for f in files:
        rs, meta = rows_of(f)
        field = meta.get('field') or (rs[0].get('field') if rs else None)
        blk = os.path.basename(f)
        ss = meta.get('served_sha256') or meta.get('served_sha')
        cur = hashlib.sha256(craw).hexdigest()[:16]
        if ss and not str(ss).startswith(cur):
            print('note       %s was cut against chunk %s; the served chunk is %s now, so the per-row '
                  'before-check is what decides' % (blk, str(ss)[:16], cur))
        n_ok = n_ref = n_dup = n_noop = 0
        for r in rs:
            if field != 'topic' or r.get('field') != 'topic':
                raise SystemExit('STOP: %s names field %r, not topic' % (blk, field))
            k = str(r.get('id') or r.get('item_id'))
            if k not in by:
                n_ref += 1
                continue
            if k in seen:
                n_dup += 1
                continue
            blkpos = pos.get(blk)
            if k in won and blkpos is not None and pos.get(won[k], -1) > blkpos:
                refused['superseded-by:' + won[k]] = refused.get('superseded-by:' + won[k], 0) + 1
                superseded.append((k, won[k]))
                continue
            rl = rulings.get(k)
            if rl and rl.get('superseded') == blk:
                refused['ruled-superseded-by:' + rl['winner']] = refused.get('ruled-superseded-by:' + rl['winner'], 0) + 1
                superseded.append((k, rl['winner']))
                continue
            cur_topic = by[k].get('topic')
            ok = norm(cur_topic) == norm(r['before'])
            if not ok and r.get('served_topic') is not None:
                ok = norm(cur_topic) == norm(r['served_topic'])
            if not ok:
                n_ref += 1
                continue
            if norm(r['before']) == norm(r['after']):
                n_noop += 1
                continue
            by[k]['topic'] = r['after']
            seen[k] = blk
            applied.append(k)
            n_ok += 1
        per.append((blk, len(rs), n_ok, n_ref, n_dup, n_noop))
    print('%-56s %5s %5s %5s %4s %5s' % ('block', 'rows', 'appl', 'refu', 'dup', 'nochg'))
    for blk, n, ok, ref, dup, noop in per:
        print('%-56s %5d %5d %5d %4d %5d' % (blk[:56], n, ok, ref, dup, noop))

    changed = [k for k in by if norm(by[k]) != before[k]]
    fields = set()
    for k in changed:
        old = json.loads(before[k])
        fields |= {f for f in set(by[k]) | set(old) if norm(by[k].get(f)) != norm(old.get(f))}
    if set(changed) != set(applied):
        raise SystemExit('STOP: %d rows differ, %d were meant to' % (len(changed), len(applied)))
    if fields != {'topic'}:
        raise SystemExit('STOP: fields that differ are %r, not topic alone' % sorted(fields))
    if len(rows) != EXPECT_ITEMS:
        raise SystemExit('STOP: item count changed')
    if refused:
        print('refused    %s' % dict(refused))
    if superseded:
        print('superseded %d row(s) refused with the winning block named: %s'
              % (len(superseded), ', '.join('%s<-by %s' % (a, b) for a, b in superseded[:6])))
    print('contained  %d ids unique and applied, %d rows differ, %d byte-identical, item count %d unchanged, '
          'the only field that differs anywhere in the file is TOPIC'
          % (len(applied), len(changed), len(rows) - len(changed), len(rows)))

    new_bytes = (pre + enc(rows) + post).encode('utf-8')
    new_name = 'step1-%s.js' % hashlib.sha256(new_bytes).hexdigest()[:16]
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    idx2 = idx.replace('./' + name, './' + new_name).replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or name in idx2:
        raise SystemExit('STOP: index repoint did not land cleanly')
    print('chunk out  %s -> %s (%d -> %d B)' % (name, new_name, len(craw), len(new_bytes)))
    print('registry   must be rebuilt: it names %s in banks.ug.bank' % name)
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0

    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, new_name), 'wb').write(new_bytes)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    # registry: it names the chunk, so it has to follow
    sys.path.insert(0, os.path.join(ROOT, '_dev'))
    from registry_rebuild import rebuild
    reg_name = re.search(r'\./(registry-[a-f0-9]+\.js)', idx).group(1)
    reg_raw = urllib.request.urlopen(SITE + reg_name).read().decode('utf-8')
    reg_txt, counts = rebuild(rows, new_name, reg_raw)
    new_reg = 'registry-%s.js' % hashlib.sha256(reg_txt.encode('utf-8')).hexdigest()[:16]
    open(os.path.join(ROOT, new_reg), 'w', encoding='utf-8').write(reg_txt)
    idx3 = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read().replace('./' + reg_name, './' + new_reg)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx3)
    print('registry   %s -> %s' % (reg_name, new_reg))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    for f in (new_name, new_reg):
        if f not in b['emitted']:
            b['emitted'].append(f)
    b['sha256'][new_name] = hashlib.sha256(new_bytes).hexdigest()
    if name not in b['retainedModules']:
        b['retainedModules'].append(name)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    ledger['applied'].append({'label': label, 'at': now, 'blocks': [os.path.basename(f) for f in files],
                              'ids': applied, 'superseded': [list(x) for x in superseded]})
    json.dump(ledger, open(ledger_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'label': label, 'chunk': new_name, 'blocks': per, 'applied': applied},
              open('/tmp/step1_fold_%s.json' % label, 'w', encoding='utf-8'), ensure_ascii=False)
    print('written    %s, %s, index.html, sw.js, build.json, version.json' % (new_name, new_reg))
    return 0


if __name__ == '__main__':
    sys.exit(main())
