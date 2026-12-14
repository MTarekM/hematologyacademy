#!/usr/bin/env python3
"""Fold the 996 Step 3 repairs into c:ug-items, leaving the other 3,839 rows byte identical.

The repaired file carries its own rules and this script obeys them:
  - only the fields named in the repair log for that row are written; everything else on the row stays
    as the pack has it, so the derived fields (id, ak, ch, sec, n, grp, tag, step, chapter, member,
    origin, layer) cannot move
  - the quoted-source fields (source, source_book, guideline_source) are never written, so a British
    spelling inside a quoted title survives
  - the 929 rows the repair did not touch must come out byte identical

Nothing here treats the repair file as a source of truth for the bank: Step 3 has no plaintext, so the
check after this fold is pack-internal by construction.
"""
import base64, gzip, hashlib, json, os, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
REP = '/downloads/step3-repaired-rows-2026-12-14-a83b725c.json'
LOG = '/downloads/step3-repair-log-2026-12-14-f416dfff.json'
CMP = ('stem', 'ask', 'options', 'answer', 'explanation', 'distractors', 'option_notes', 'topic')


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', '/tmp/fold3.bin', BASE + name], capture_output=True)
    return open('/tmp/fold3.bin', 'rb').read()


def main():
    meta = json.loads(fetch('meta.json'))
    part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    old_ct = fetch(part['n'])
    old_sha = hashlib.sha256(old_ct).hexdigest()
    print('old part', part['n'], len(old_ct), 'B sha256', old_sha)
    rows = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), old_ct, None)))
    print('old pack rows', len(rows), 'options', sum(len(r.get('options') or []) for r in rows))
    print('old step3 rows', sum(1 for r in rows if str(r.get('step')) == '3'))

    rep = json.load(open(REP))['rows']
    log = json.load(open(LOG))['changes']
    rep_by = {str(r['id']): r for r in rep}
    chg_by = {str(c['id']): c['fields'] for c in log}
    print('repair file rows', len(rep), 'log rows', len(log), 'same id set:', set(rep_by) == set(chg_by))

    derived = set(json.load(open(REP))['meta']['derived_fields_untouched'])
    quoted = set(json.load(open(REP))['meta']['quoted_source_fields_untouched'])

    new_rows, touched, missing, bad_derived = [], 0, [], 0
    for r in rows:
        rid = str(r.get('id'))
        if str(r.get('step')) == '3' and rid in chg_by:
            src = rep_by[rid]
            row = dict(r)
            for f in chg_by[rid]:
                if f in derived or f in quoted:
                    bad_derived += 1
                    continue
                row[f] = src.get(f)
            new_rows.append(row)
            touched += 1
        else:
            new_rows.append(r)
    pack3 = {str(r.get('id')) for r in rows if str(r.get('step')) == '3'}
    missing = sorted(set(chg_by) - pack3)
    print('rows written', touched, '| repair ids not in the pack:', len(missing), missing[:5])
    print('attempts to write a derived or quoted-source field:', bad_derived)

    # the 929 rows the repair did not touch must be byte identical, and the untouched fields on the 996 too
    old_by = {str(r.get('id')): r for r in rows}
    not_touched_ids = sorted(pack3 - set(chg_by))
    changed_untouched = [i for i in not_touched_ids
                         if json.dumps(old_by[i], sort_keys=True) != json.dumps({str(r['id']): r for r in new_rows}[i], sort_keys=True)]
    print('step3 rows the repair did not touch', len(not_touched_ids), 'of those changed by this fold:', len(changed_untouched))
    guard = []
    new_by = {str(r['id']): r for r in new_rows}
    for rid, fs in chg_by.items():
        for f, v in old_by[rid].items():
            if f in fs:
                continue
            if json.dumps(v, sort_keys=True) != json.dumps(new_by[rid].get(f), sort_keys=True):
                guard.append((rid, f))
    print('fields outside the log that moved on a repaired row:', len(guard), guard[:5])

    print('new pack rows', len(new_rows), 'options', sum(len(r.get('options') or []) for r in new_rows))
    plain = json.dumps(new_rows, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    gz = gzip.compress(plain, 9, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gz, None)
    h = hashlib.sha256(ct).hexdigest()
    name = h[:16] + '.bin'
    open(os.path.join(ROOT, name), 'wb').write(ct)
    print('new part', name, len(ct), 'B sha256', h)

    back = json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv, ct, None)))
    print('round-trip rows', len(back), 'options', sum(len(r.get('options') or []) for r in back))
    bb = {str(r['id']): r for r in back}
    diff = 0
    for rid in chg_by:
        for f in CMP:
            if f not in rep_by[rid] and f not in bb[rid]:
                continue
            if json.dumps(bb[rid].get(f), sort_keys=True) != json.dumps(rep_by[rid].get(f), sort_keys=True):
                diff += 1
                if diff < 6:
                    print('  differs', rid, f)
    print('repaired ids checked', len(chg_by), 'field comparisons differing', diff, 'over fields', ','.join(CMP))

    meta['files'] = [dict(x, n=name, iv=base64.b64encode(iv).decode(), sz=len(ct), h=h) if x['k'] == 'c:ug-items' else x
                     for x in meta['files']]
    open(os.path.join(ROOT, 'meta.json'), 'w').write(json.dumps(meta, separators=(',', ':')))
    print('meta.json updated for c:ug-items ->', name)
    print('PACK_SHA', h)
    if diff or guard or bad_derived or missing:
        raise SystemExit('fold does not satisfy its own guards; not deployable')


if __name__ == '__main__':
    sys.exit(main())
