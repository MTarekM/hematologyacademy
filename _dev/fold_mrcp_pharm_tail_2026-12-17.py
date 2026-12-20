#!/usr/bin/env python3
"""Fold the unfolded tail of the MRCP Part 2 pharmacology tranche into c:mrcp-items, and normalise
the answer field to integer on every row of the pack.

WHY THIS IS ONE BUILD: a pack rebuild is expensive and each one is a chance to ship something wrong,
so the additions and the type normalisation go out together.

WHAT IT FOLDS: every row in the delivery payloads named on the command line whose id is NOT already
in the served pack. A row whose id is served is skipped and counted, never overwritten - so a payload
delivered twice, or delivered against an older base, cannot damage a served row.

WHAT IT NORMALISES: any row whose answer is a string of digits becomes that integer. A string that is
not a digit STOPS the run and is named, rather than being coerced. After the rewrite every row's answer
must be an int within range(0, len(options)) or the run stops.

Guards, all fail-closed and printed:
  - the part on disk must hash to the sha256 the worktree meta.json records for it;
  - every payload row's id must fall inside the range its own file name declares;
  - a payload row may not carry a field the pack's field union does not already have;
  - every pre-existing row must re-serialise byte-identically;
  - the only field any row may change is `answer`, and only from a digit string to the same integer;
  - the new part must decrypt and gunzip to exactly the list that was built.

usage: fold_mrcp_pharm_tail_2026-12-17.py --payload F [--payload F ...] [--write]
"""
import argparse, base64, datetime, gzip, hashlib, json, os, re, subprocess, sys

sys.path.insert(0, '/downloads/z299/_dev')
from version_write import next_build, write_version
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

# Withdrawn, or removed as a same-part duplicate, by the bank's own ledgers. These are absent from the
# pack on purpose: folding one would put a withdrawn item back in front of students. A payload that
# carries any of them is refused outright rather than folded-minus-that-row, because a payload built
# over the wrong base is evidence about itself, not about this pack.
WITHDRAWN = {143, 267, 277, 278, 405, 411, 412, 413, 415, 416, 417, 425, 426, 429, 442, 451, 454,
             455, 456, 458, 463, 473}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', action='append', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:mrcp-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    h = hashlib.sha256(blob).hexdigest()
    if h != row['h']:
        raise SystemExit('STOP: the part on disk is %s, meta.json records %s' % (h[:16], row['h'][:16]))
    items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
    before = json.loads(json.dumps(items))
    by = {x['id']: x for x in items}
    fields = set()
    for x in items:
        fields |= set(x.keys())
    content_sha = hashlib.sha256(enc(items).encode()).hexdigest()
    print('store      c:mrcp-items %s, %d B, %d rows, content sha %s' % (row['n'], len(blob), len(items), content_sha[:16]))
    print('           %d rows with a string answer' % sum(1 for x in items if isinstance(x.get('answer'), str)))

    added, skipped, payload_report = [], [], []
    for p in a.payload:
        raw = open(p, 'rb').read()
        d = json.loads(raw)
        rows = d['items'] if isinstance(d, dict) else d
        m = re.search(r'-(\d+)-(\d+)-', os.path.basename(p))
        lo, hi = (int(m.group(1)), int(m.group(2))) if m else (None, None)
        n_add = n_skip = 0
        for r in rows:
            n = int(str(r['id']).rsplit('-', 1)[1])
            if lo is not None and not (lo <= n <= hi):
                raise SystemExit('STOP: %s carries %s outside the %d..%d its file name declares' % (os.path.basename(p), r['id'], lo, hi))
            extra = set(r.keys()) - fields
            if extra:
                raise SystemExit('STOP: %s carries fields the pack never had: %s' % (r['id'], sorted(extra)))
            if str(r['id']).startswith('MRCP2-PHARM-') and n in WITHDRAWN:
                raise SystemExit('STOP: %s carries %s, which the bank WITHDREW (or removed as a same-part '
                                 'duplicate). Folding it would restore a withdrawn row; refusing the payload.'
                                 % (os.path.basename(p), r['id']))
            if r['id'] in by:
                skipped.append(r['id']); n_skip += 1; continue
            items.append(r); by[r['id']] = r; added.append(r['id']); n_add += 1
        payload_report.append((os.path.basename(p), hashlib.sha256(raw).hexdigest(), len(rows), n_add, n_skip))
        print('  %-52s %d rows | added %d | already served %d' % (os.path.basename(p)[:52], len(rows), n_add, n_skip))

    print('additions  %d rows: %s .. %s' % (len(added), min(added), max(added)) if added else 'additions  none')
    print('replaced   0 rows - every id in the payloads was either absent from the pack or skipped as served; '
          'nothing was overwritten')
    print('           %d rows skipped as already served' % len(skipped))

    # --- the answer normalisation, on every row of the pack
    changed = []
    for x in items:
        v = x.get('answer')
        if isinstance(v, str):
            s = v.strip()
            if not s.isdigit():
                raise SystemExit('STOP: %s carries answer %r, which is not a digit - named, not coerced' % (x['id'], v))
            x['answer'] = int(s)
            changed.append((x['id'], v, x['answer']))
    bad = [x['id'] for x in items
           if not isinstance(x.get('answer'), int) or not (0 <= x['answer'] < len(x.get('options') or []))]
    if bad:
        raise SystemExit('STOP: %d rows still have an unusable answer after normalisation: %s' % (len(bad), bad[:5]))
    print('answers    %d strings normalised to integers; every row now carries an int in range; 0 unusable'
          % len(changed))
    if changed:
        from collections import Counter
        print('           was: %s' % dict(Counter(v for _, v, _ in changed)))
        print('           first five: %s' % changed[:5])

    # --- containment: nothing but answer may move, and only on rows that carried a string
    bad_rows = []
    for o, n in zip(before, items):
        if o['id'] != n['id']:
            bad_rows.append(o['id']); continue
        if isinstance(o.get('answer'), str):
            oo = dict(o); oo['answer'] = int(oo['answer'])
            if enc(oo) != enc(n):
                bad_rows.append(o['id'])
        elif enc(o) != enc(n):
            bad_rows.append(o['id'])
    if bad_rows:
        raise SystemExit('STOP: rows changed beyond the answer field: %r' % bad_rows[:5])
    print('containment %d pre-existing rows: only the %d answer fields moved, nothing else' % (len(before), len(changed)))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h2 = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h2[:16]
    back = json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv, ct, None)))
    if enc(back) != enc(items):
        raise SystemExit('STOP: the new part does not decrypt to the list that was built')
    print('blob       %s -> %s (%d -> %d B), %d -> %d rows'
          % (row['n'], name, len(blob), len(ct), len(before), len(items)))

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
    print('written    %s, meta.json (v4, measured_build %s), version.json, build.json, index.html, sw.js'
          % (name, nxt))
    json.dump({'build': nxt, 'part': name, 'part_sha256': h2, 'rows_before': len(before), 'rows_after': len(items),
               'added': added, 'skipped': skipped, 'answer_changes': changed, 'payloads': payload_report},
              open('/tmp/mrcp_tail_fold_report.json', 'w'), indent=1)
    print('report     /tmp/mrcp_tail_fold_report.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
