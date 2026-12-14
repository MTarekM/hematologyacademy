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
    if isinstance(add, dict) and 'rows' in add:
        entries = add['rows']
    elif isinstance(p.get('items'), list):
        add = {}
        entries = p['items']
    else:
        raise SystemExit('STOP: no additions class in the payload (keys: %r)' % sorted(p.keys()))
    print('payload    %s sha %s | %d additions' % (os.path.basename(payload_path), got[:16], len(entries)))

    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    chunk_name = re.search(r'\./(step1-[a-f0-9]+\.js)', idx).group(1)
    reg_name = re.search(r'\./(registry-[a-f0-9]+\.js)', idx).group(1)
    craw = urllib.request.urlopen(SITE + chunk_name).read()
    csha = hashlib.sha256(craw).hexdigest()
    base = p.get('base') or {}
    if base.get('sha256') and base['sha256'] != csha:
        raise SystemExit('STOP: served chunk sha %s is not the payload base %s' % (csha, base['sha256']))

    txt = craw.decode('utf-8')
    pre = 'window.__UGDATA='
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    if pre + enc(rows) + txt[j:] != txt:
        raise SystemExit('STOP: re-serialising the parsed rows does not reproduce the served bytes')
    print('chunk      %s, %d rows, sha %s' % (chunk_name, len(rows), csha[:16]))
    if base.get('item_count') is not None and int(base['item_count']) != len(rows):
        raise SystemExit('STOP: served chunk has %d rows, payload base declares %s' % (len(rows), base['item_count']))

    ids = {r['id'] for r in rows}
    new_rows = []
    for e in entries:
        if isinstance(e, dict) and isinstance(e.get('after'), dict):
            rec = e['after']
            if e.get('op') not in (None, 'insert'):
                raise SystemExit('STOP: %s carries op %r, not an insert' % (e.get('id'), e.get('op')))
            if e.get('before') is not None:
                raise SystemExit('STOP: %s carries a before row; that is a repair, not an addition' % e.get('id'))
            if e.get('after_row_sha256') and hashlib.sha256(enc(rec).encode('utf-8')).hexdigest() != e['after_row_sha256']:
                raise SystemExit('STOP: %s after_row_sha256 does not match its own record bytes' % e.get('id'))
            if e.get('id') and e['id'] != rec.get('id'):
                raise SystemExit('STOP: %s names %r inside' % (e.get('id'), rec.get('id')))
        elif isinstance(e, dict) and 'record' in e:
            rec = e['record']
        else:
            rec = e
        if not isinstance(rec, dict) or 'id' not in rec:
            raise SystemExit('STOP: an addition is not a record: %r' % str(e)[:120])
        if rec['id'] in ids:
            raise SystemExit('STOP: %s already exists in the served chunk' % rec['id'])
        # ak at intake: absent, empty, or not the row's own id all fail. The eleven broken rows in
        # the served bank got there by having no ak at all, so absence has to be refused too.
        if 'ak' not in rec:
            raise SystemExit('STOP: %s carries no ak field; an item entering the bank must be keyed on ak' % rec['id'])
        if not str(rec.get('ak') or '').strip():
            raise SystemExit('STOP: %s carries an empty ak' % rec['id'])
        if rec['ak'] != 'aq' + rec['id']:
            raise SystemExit('STOP: %s carries ak %r, not its own id' % (rec['id'], rec['ak']))
        if 'distractors' in rec and 'sec' in rec and len(rec) != 19:
            raise SystemExit('STOP: %s carries %d fields, not the 19-field chunk shape' % (rec['id'], len(rec)))
        ids.add(rec['id'])
        new_rows.append((e.get('position') if isinstance(e, dict) else None, rec))
    named = add.get('named_ids')
    if named is not None and sorted(named) != sorted(r['id'] for _, r in new_rows):
        raise SystemExit('STOP: additions.named_ids %r is not the ids carried' % (named,))
    if add.get('expected_landing_count') is not None and int(add['expected_landing_count']) != len(new_rows):
        raise SystemExit('STOP: %d additions, payload declares %s' % (len(new_rows), add['expected_landing_count']))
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

    # A class closed by a payload is not closed: the nine rows added at z557 landed with a source_page
    # and no source key, hours after the 502-row citation class was "closed". This refuses the class at
    # the only place that can: the publish. It runs on the rows about to be written, before anything is.
    from source_page_without_source import check as check_source_pages
    check_source_pages(out_rows, os.path.join(ROOT, '_dev', 'source-defect-exemptions.json'))
    print('source guard %d row(s) carry a source_page and no source; every one is a named exemption'
          % len([1 for r in out_rows if r.get('source_page') and not r.get('source')]))

    new_bytes = (pre + enc(out_rows) + txt[j:]).encode('utf-8')
    new_name = 'step1-%s.js' % hashlib.md5(new_bytes).hexdigest()[:8]
    reg_served = urllib.request.urlopen(SITE + reg_name).read().decode('utf-8')
    reg_txt, counts = rebuild(out_rows, new_name, reg_served)
    reg_name2 = 'registry-%s.js' % hashlib.sha256(reg_txt.encode()).hexdigest()[:8]
    print('registry   rebuilt from %d rows; total %d; %d chapters' % (len(out_rows), len(out_rows), len(counts)))
    declared = (p.get('registry') or {}).get('chapter_counts') or {}
    if declared:
        bad = []
        for ch, pair in declared.items():
            if ch not in counts:
                bad.append('%s: not in rebuilt registry' % ch)
            elif counts[ch] != int(pair['after']):
                bad.append('%s: rebuilt %d, declared after %s' % (ch, counts[ch], pair['after']))
        extra = [ch for ch in counts if ch not in declared]
        if extra:
            bad.append('chapters in rebuilt registry the payload does not name: %r' % extra)
        if bad:
            raise SystemExit('STOP: chapter reconciliation failed: ' + '; '.join(bad))
        moved = {ch: (int(pair['before']), counts[ch]) for ch, pair in declared.items() if int(pair['before']) != counts[ch]}
        print('chapters   %d declared, %d moved: %r' % (len(declared), len(moved), moved))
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


def _refusal_record(why):
    """A refusal that writes nothing must still leave a record.

    Every refusal in main() is a SystemExit before any write, which is the right behaviour and the
    reason nothing was ever silently dropped. The cost of it is that a refusal leaves no commit, no
    receipt and no trace at all: four blocks sat unserved for a day because the only evidence that a
    fold did not happen was a block that was not there. So the refusal itself is written down.

    What is recorded: when, which payload and its sha256, the label, whether --write was passed, the
    reason verbatim, and two fields lifted from the payload when they can be found - the declared
    landing count and the row the reason names. A field that cannot be determined is recorded as null
    rather than guessed.
    """
    rec = {'at': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
           'script': 'fold_step1_additions.py', 'reason': str(why),
           'payload': None, 'payload_sha256': None, 'label': None, 'write': '--write' in sys.argv,
           'declared_landing_count': None, 'row': None}
    try:
        if len(sys.argv) > 1:
            rec['payload'] = os.path.basename(sys.argv[1])
            raw = open(sys.argv[1], 'rb').read()
            rec['payload_sha256'] = hashlib.sha256(raw).hexdigest()
        if len(sys.argv) > 3:
            rec['label'] = sys.argv[3]
        if rec['payload']:
            d = json.loads(raw.decode('utf-8'))
            add = d.get('additions') if isinstance(d, dict) else None
            if isinstance(add, dict):
                rec['declared_landing_count'] = add.get('expected_landing_count')
            named = re.findall(r"[A-Za-z0-9_-]+-[A-Za-z]+-\d+", str(why))
            rec['row'] = named[0] if named else None
    except Exception as e:
        rec['lift_error'] = type(e).__name__
    try:
        with open(os.path.join(ROOT, '_dev', 'refusals.log'), 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
        print('REFUSAL RECORDED in _dev/refusals.log: %s' % str(why)[:160])
    except Exception as e:
        print('WARNING: the refusal could not be recorded (%s). The refusal itself stands.' % e)


if __name__ == '__main__':
    try:
        code = main()
    except SystemExit as e:
        if e.code not in (0, None):
            _refusal_record(e.code)
        raise
    sys.exit(code)
