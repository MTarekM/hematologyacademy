#!/usr/bin/env python3
"""Apply the licence ruling to the served MRCP pack: remove fact_source from the rows that carry it.

WHAT THE RULING SAYS: the verbatim page sentence is working-file only. The pack keeps it; the served
row drops it. source_page and source stay on every row, so provenance is still readable by page key
and by named source - which is what makes the removal safe rather than a loss.

THE GUARD THAT MAKES THIS A STRIP AND NOT AN OVERWRITE: for every payload row, the served row with
fact_source removed must re-serialise BYTE-IDENTICALLY to the payload row. If any other field moved,
the run stops and names the row - a payload that changes two things cannot be used to prove it changed
one.

usage: fold_mrcp_strip_fact_source_2026-12-18.py --payload F --expect-payload-sha SHA
         --expect-rows N [--write]
"""
import argparse, base64, datetime, gzip, hashlib, json, os, re, subprocess, sys

sys.path.insert(0, '/downloads/z299/_dev')
from version_write import next_build, write_version
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
dig = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def segs_of(s):
    parts = re.split(r'(?:^|\s)([A-E])\s*:\s*', s or '')
    it = iter(parts[1:])
    return [(l, t.strip()) for l, t in zip(it, it)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--expect-payload-sha', required=True)
    ap.add_argument('--expect-rows', type=int, required=True)
    ap.add_argument('--expect-fact-source', type=int, default=None,
                    help='combined mode: how many payload rows must have carried fact_source in the served pack')
    ap.add_argument('--expect-hold-label', type=int, default=None,
                    help='combined mode: how many served option_notes values must contain the hold label')
    ap.add_argument('--mode', choices=['strip', 'combined'], default='strip',
                    help='strip: every row must reduce to its payload row by removing fact_source and nothing else. '
                         'combined: a row may also drop option_notes, and the writer names every field that moved on '
                         'every row rather than allowing a silent second change.')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    raw = open(a.payload, 'rb').read()
    if hashlib.sha256(raw).hexdigest() != a.expect_payload_sha:
        raise SystemExit('STOP: the payload on disk is %s, not the %s named' % (hashlib.sha256(raw).hexdigest()[:16], a.expect_payload_sha[:16]))
    P = json.loads(raw)
    items = P['items']
    print('payload    %s  %d B  sha %s  %d rows' % (os.path.basename(a.payload), len(raw), hashlib.sha256(raw).hexdigest()[:16], len(items)))
    if len(items) != a.expect_rows:
        raise SystemExit('STOP: the payload carries %d rows, the caller named %d' % (len(items), a.expect_rows))

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:mrcp-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    h = hashlib.sha256(blob).hexdigest()
    if h != row['h']:
        raise SystemExit('STOP: the part on disk is %s, meta.json records %s' % (h[:16], row['h'][:16]))
    rows = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
    before = json.loads(json.dumps(rows))
    by = {x['id']: i for i, x in enumerate(rows)}
    print('store      c:mrcp-items %s, %d B, %d rows' % (row['n'], len(blob), len(rows)))
    print('           rows carrying fact_source before: %d' % sum(1 for x in rows if 'fact_source' in x))

    ids = [x['id'] for x in items]
    if len(set(ids)) != len(ids):
        raise SystemExit('STOP: the payload repeats an id')
    missing = [i for i in ids if i not in by]
    if missing:
        raise SystemExit('STOP: %d payload ids are not served: %s' % (len(missing), missing[:5]))

    problems, no_fs = [], []
    allowed = {'fact_source'} if a.mode == 'strip' else {'fact_source', 'option_notes', 'distractors'}
    moved = {}
    had_fs, hold_label, notes_removed = 0, 0, 0
    row_diffs = P.get('row_diffs') or {}
    diff_mismatch = []
    for it in items:
        s = rows[by[it['id']]]
        has_fs = bool((s.get('fact_source') or '').strip())
        if has_fs:
            had_fs += 1
        elif a.mode == 'strip':
            no_fs.append(it['id'])
        if 'option_notes' in s and 'option_notes' not in it:
            notes_removed += 1
            if 'Holds:' in json.dumps(s.get('option_notes')):
                hold_label += 1
        if 'option_notes' in it:
            problems.append((it['id'], ['option_notes survived']))
        changed = tuple(sorted(k for k in set(s) | set(it) if s.get(k) != it.get(k)))
        moved[changed] = moved.get(changed, 0) + 1
        unexpected = [k for k in changed if k not in allowed]
        if unexpected:
            problems.append((it['id'], unexpected))
        if dig(it) != (P.get('row_digests') or {}).get(it['id']):
            problems.append((it['id'], ['digest']))
        if a.mode == 'combined':
            notes = s.get('option_notes') or []
            stripped = [re.sub(r'^Holds:\s*', '', str(n)).strip() for n in notes]
            d = it.get('distractors') or ''
            if 'Holds:' in d:
                problems.append((it['id'], ['hold label survived in distractors']))
            missing_notes = [n for n in stripped if n and n not in d]
            if missing_notes:
                problems.append((it['id'], ['note text missing from distractors']))
            if len(segs_of(d)) != len(stripped):
                problems.append((it['id'], ['distractor segment count %d != %d notes' % (len(segs_of(d)), len(stripped))]))
        if row_diffs:
            declared = row_diffs.get(it['id'])
            if declared is not None and bool(declared) != has_fs:
                diff_mismatch.append(it['id'])
    if no_fs:
        raise SystemExit('STOP: %d served rows among the payload do not carry fact_source: %s' % (len(no_fs), no_fs[:5]))
    print('counts     fact_source present before on %d of %d payload rows; option_notes removed on %d; of those %d carried the hold label'
          % (had_fs, len(items), notes_removed, hold_label))
    if a.expect_fact_source is not None and had_fs != a.expect_fact_source:
        raise SystemExit('STOP: %d rows carried fact_source, the caller named %d' % (had_fs, a.expect_fact_source))
    if a.expect_hold_label is not None and hold_label != a.expect_hold_label:
        raise SystemExit('STOP: %d rows carried the hold label, the caller named %d' % (hold_label, a.expect_hold_label))
    if diff_mismatch:
        raise SystemExit('STOP: the payload\'s own row_diffs disagree with the pack on %d rows: %r' % (len(diff_mismatch), diff_mismatch[:5]))
    if problems:
        raise SystemExit('STOP: %d rows change a field this fold does not own: %r' % (len(problems), problems[:5]))
    print('guard      every one of the %d rows changes only within %s' % (len(items), sorted(allowed)))
    print('named diff per row (fields that moved -> how many rows):')
    for k, n in sorted(moved.items(), key=lambda kv: -kv[1]):
        print('           %-40s %d rows' % (', '.join(k) if k else '(nothing?)', n))
    if a.mode == 'strip':
        if set(moved) != {('fact_source',)}:
            raise SystemExit('STOP: strip mode requires every row to differ by fact_source alone; the payload also moves %r'
                             % [k for k in moved if k != ('fact_source',)])
    print('guard      every payload row reproduces its own digest under the payload\'s convention: %d of %d' % (len(items), len(items)))
    print('guard      source_page present on %d of %d, source present on %d of %d'
          % (sum(1 for it in items if (it.get('source_page') or '').strip()), len(items),
             sum(1 for it in items if (it.get('source') or '').strip()), len(items)))

    for it in items:
        rows[by[it['id']]] = it
    if len(rows) != len(before):
        raise SystemExit('STOP: the row count moved')
    touched = [o['id'] for o, n in zip(before, rows) if enc(o) != enc(n)]
    if sorted(touched) != sorted(ids):
        raise SystemExit('STOP: %d rows differ, %d were named' % (len(touched), len(ids)))
    print('containment %d rows differ, all named; the other %d are byte-identical; row count %d unchanged'
          % (len(touched), len(before) - len(touched), len(rows)))
    print('           fact_source present after: %d' % sum(1 for x in rows if 'fact_source' in x))

    back = list(rows)
    for i, o in enumerate(before):
        back[i] = o
    if enc(back) != enc(before):
        raise SystemExit('STOP: restoring the served rows does not reproduce the served pack')

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(rows).encode(), mtime=0), None)
    h2 = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h2[:16]
    rt = json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv, ct, None)))
    if enc(rt) != enc(rows):
        raise SystemExit('STOP: the new part does not decrypt to the list that was built')
    print('blob       %s -> %s (%d -> %d B), %d rows' % (row['n'], name, len(blob), len(ct), len(rows)))

    nxt = next_build(ROOT)
    print('build      -> %s' % nxt)
    if not a.write:
        print('\ndry run: nothing written')
        return 0

    ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, name), 'wb').write(ct)
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h2
    meta['v'] = 4
    meta['measured_build'] = nxt
    meta['measured_at'] = ts
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    write_version(ROOT, nxt, ts)
    r = subprocess.run([sys.executable, os.path.join(ROOT, '_dev', 'stamp_build_meta.py')], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit('STOP: stamp_build_meta.py failed: %s' % (r.stderr or r.stdout))
    print('written    %s, meta.json (v4, measured_build %s), version.json, build.json, index.html, sw.js' % (name, nxt))
    json.dump({'build': nxt, 'part': name, 'part_sha256': h2, 'rows': len(rows), 'stripped': sorted(ids),
               'before_part': before and row.get('n')}, open('/tmp/mrcp_strip_report.json', 'w'), indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
