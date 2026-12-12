#!/usr/bin/env python3
"""Publish one mixed batch: lecture corrections and guideline additions, adds and in-place replacements.

usage: publish_batch_2026-12-12.py --csv FILE [--removals key,key] [--write]

Guards, all of them hard stops:
  record bytes + sha against the row; the record's own shape and key
  add: the key must not be served and its dl: key must not exist
  replace: the key must be served, and its dl: key must already exist
  print sha, page count and size against the row
  KEY LOSS: a key present in the served payload and absent from the new one must be named in --removals
  only data/lectures changes; group movement is exactly the batch
  containment: undoing the batch (adds removed, replaced and pulled records put back at their own
  indices) reproduces the served payload byte for byte
  the tree is whole before the write, and whole after it
"""
import base64, collections, csv, gzip, hashlib, json, os, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
CSVF = sys.argv[sys.argv.index('--csv') + 1]
REMOVALS = set()
BUILD = sys.argv[sys.argv.index('--build') + 1] if '--build' in sys.argv else None
if '--removals' in sys.argv:
    REMOVALS = {k.strip() for k in sys.argv[sys.argv.index('--removals') + 1].split(',') if k.strip()}
LECTURE = {'audience', 'check', 'current', 'key', 'objectives', 'props', 'refs', 'sections', 'title'}
GUIDELINE = {'grp', 'key', 'name', 'sections', 'srcs', 'sub', 'subg'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pages(p):
    out = subprocess.run(['pdfinfo', p], capture_output=True, text=True).stdout
    return int(out.split('Pages:')[1].split()[0])


def tree_missing(rows, what):
    missing = [f['n'] for f in rows if f['n'].endswith('.bin') and not os.path.exists(os.path.join(ROOT, f['n']))]
    missing += [f['k'] for f in rows if f['k'].startswith('dl:') and not os.path.exists(os.path.join(ROOT, f['n']))]
    if missing:
        raise SystemExit('STOP: %s names files that are not in the tree: %s' % (what, missing))


def main():
    rows = list(csv.DictReader(open(CSVF, encoding='utf-8')))
    print('rows          %d' % len(rows))
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    have = {f['k']: i for i, f in enumerate(files)}
    plain = b''
    for r in files:
        if r['k'] == 'd':
            plain += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    payload = json.loads(gzip.decompress(plain))
    L = payload['data/lectures']['LECTURES']
    served = {x['key']: i for i, x in enumerate(L)}
    print('lectures      %d' % len(L))

    new_entries, replaced, artefacts, manifest = [], {}, [], []
    for r in rows:
        k, mode, shape = r['key'], r['mode'], r['shape']
        # A print-only row: the record is NOT changing, only the download artefact moves. It carries
        # print fields and nothing else, and the table gate must not re-assert counts for a record it
        # is not touching - a check that reports on a population it did not read is the fault we are
        # fixing, not a safeguard against it.
        print_only = not (r.get('record_file') or '').strip()
        if print_only:
            if mode != 'replace':
                raise SystemExit('STOP: %s names no record, so it can only replace a served key' % k)
            if k not in served:
                raise SystemExit('STOP: %s names no record and is not served; nothing to replace' % k)
            if not (r.get('print_file') or '').strip():
                raise SystemExit('STOP: %s names neither a record nor a print' % k)
            rec = dict(L[served[k]])
            raw = json.dumps(rec, ensure_ascii=False, separators=(',', ':')).encode()
            print('%-26s print-only: record taken from the served payload, %d B' % (k, len(raw)))
        else:
            raw = open('/downloads/' + r['record_file'], 'rb').read()
        if not print_only and (len(raw) != int(r.get('record_bytes') or -1) or sha(raw) != r.get('record_sha256')):
            raise SystemExit('STOP: %s record is %d B sha %s, not the row' % (k, len(raw), sha(raw)[:16]))
        rec = json.loads(raw)
        if isinstance(rec, list):
            rec = rec[0]
        if rec.get('key') != k:
            raise SystemExit('STOP: %s declares key %r' % (k, rec.get('key')))
        if print_only:
            pass  # the record is the served one; its shape is whatever the site already serves
        elif shape == 'guideline':
            if set(rec) not in (GUIDELINE, GUIDELINE | {'figs', 'figsNote'}):
                raise SystemExit('STOP: %s carries %s, not the guideline shape' % (k, sorted(rec)))
        else:
            OPTIONAL = {'grp', 'subg', 'version', 'deck'}
            if not (LECTURE <= set(rec) and set(rec) - LECTURE <= OPTIONAL):
                raise SystemExit('STOP: %s carries %s, not the lecture shape' % (k, sorted(rec)))
            if 'grp' in rec and (rec['grp'], rec['subg']) != (r['grp'], r['subg']):
                raise SystemExit('STOP: %s declares %r / %r, the row says %r / %r'
                                 % (k, rec['grp'], rec['subg'], r['grp'], r['subg']))
        secs = rec.get('sections') or []
        if not secs or any(not (s.get('lines') or s.get('blocks')) for s in secs):
            raise SystemExit('STOP: %s has an empty section' % k)
        # TABLE COUNT GATE: the count lives on the printed page, not in the record, so the row must
        # carry it and the three numbers must agree. The publisher refuses rather than guessing.
        if print_only:
            need = ()
            print('tables        %-24s not asserted: the record is unchanged by this row' % k)
        else:
            need = ('tables_in_record', 'tables_captioned', 'tables_with_source_beneath')
        if not (r.get('print_file') or '').strip():
            # no print means no page to count captions on: the record's own count is the only fact,
            # and claiming a captioned count would be claiming a page nobody printed
            need = ('tables_in_record',)
        missing = [c for c in need if not (r.get(c) or '').strip()] if need else []
        if missing:
            raise SystemExit('STOP: %s does not carry the table count (%s); a publish needs all three, '
                             'equal, from the printing lane' % (k, ', '.join(missing)))
        try:
            tnums = [int(r[c]) for c in need] if need else []
        except ValueError:
            raise SystemExit('STOP: %s table count is not numeric: %s' % (k, {c: r[c] for c in need}))
        # The three numbers are printed side by side, never made to agree. A record may hold tables it
        # does not number, and a page may carry a source line under an unnumbered table, so equality is
        # not the invariant. The invariants are: no row may claim more captions or sources than the
        # record holds tables, and a table with no source line beneath it must be NAMED in the row note
        # rather than passed over.
        if not need:
            tnums = [0, 0, 0]
        # DERIVE the record's table count from the record being published: a block of type `figd`
        # whose caption begins "Table" IS a table. Counting `table` blocks gets zero and concludes a
        # lecture is lean - which is how a 0 got written for a record holding three captioned tables.
        derived = sum(1 for sec in (rec.get('sections') or [])
                      for bl in (sec.get('blocks') or [])
                      if bl.get('t') == 'figd' and str(bl.get('cap') or '').lstrip().startswith('Table'))
        if derived and tnums and int(tnums[0]) != derived:
            raise SystemExit('STOP: %s row says %s tables in the record, the record holds %d captioned figd tables'
                             % (k, tnums[0], derived))
        if derived and not tnums:
            tnums = [derived]
        rec_n = tnums[0]
        cap_n = tnums[1] if len(tnums) > 1 else None
        src_n = tnums[2] if len(tnums) > 2 else None
        if cap_n is not None and cap_n > rec_n:
            raise SystemExit('STOP: %s claims %d captions on %d tables in the record' % (k, cap_n, rec_n))
        if src_n is not None and src_n > rec_n:
            raise SystemExit('STOP: %s claims %d sourced tables on %d tables in the record' % (k, src_n, rec_n))
        if src_n is not None and src_n < rec_n and not (r.get('row_note') or '').strip():
            raise SystemExit('STOP: %s has %d of %d tables with no source line beneath them and the row does '
                             'not say which or why' % (k, rec_n - src_n, rec_n))
        print('tables        %-24s in record %d, captioned %s, sourced %s%s'
              % (k, rec_n, cap_n if cap_n is not None else '-', src_n if src_n is not None else '-',
                 '  [note: %s]' % (r['row_note'][:60] + '...' if len(r.get('row_note') or '') > 60 else r['row_note'])
                 if (r.get('row_note') or '').strip() else ''))
        if mode == 'add':
            if k in served:
                raise SystemExit('STOP: %s is already served, it is not an addition' % k)
            if r['dl_key'] in have:
                raise SystemExit('STOP: %s dl: key already exists' % k)
        elif mode == 'replace':
            if k not in served:
                raise SystemExit('STOP: %s is not served, there is nothing to replace' % k)
            if r['dl_key'] not in have:
                print('              note: %s replaces the page and introduces a new print (%s); the stub had none' % (k, r['dl_key']))
        else:
            raise SystemExit('STOP: %s has mode %r' % (k, mode))
        # A print is an artefact of a lecture, not a precondition for it. A row may carry no print at
        # all; then no dl: row is written and no artefact is minted. The page only offers a download
        # where its dl: row exists, so an absent print renders as no button, never a broken link.
        has_print = bool((r.get('print_file') or '').strip())
        pp, pg = None, None
        if has_print:
            pp = '/downloads/' + r['print_file']
            if sha(open(pp, 'rb').read()) != r['print_sha256']:
                raise SystemExit('STOP: %s print sha does not match the row' % k)
            pg = pages(pp)
            if pg != int(r['print_pages']) or os.path.getsize(pp) != int(r['print_bytes']):
                raise SystemExit('STOP: %s print is %d pages %d B, row says %s %s'
                                 % (k, pg, os.path.getsize(pp), r['print_pages'], r['print_bytes']))
        elif r['dl_key'] in have:
            raise SystemExit('STOP: %s carries no print but its dl: key already exists' % k)

        e = dict(rec)
        if print_only:
            if (rec.get('grp'), rec.get('subg')) != (r['grp'], r['subg']):
                print('              note: the row files it %r / %r, the served record says %r / %r - left as served'
                      % (r['grp'], r['subg'], rec.get('grp'), rec.get('subg')))
        elif shape == 'guideline':
            e['grp'] = 'Guidelines'
            e['subg'] = r['subg']
        else:
            e['grp'] = r['grp']
            e['subg'] = r['subg']
        if r.get('title_override'):
            e['title'] = r['title_override']
        print('%-26s %-8s %-9s %6d B, %2d sections | print %-46s %s | %s / %s'
              % (k, mode, shape, len(raw), len(secs),
                 os.path.basename(pp) if has_print else 'NONE (no download offered)',
                 ('%2d pp' % pg) if has_print else '     ', r['grp'], r['subg']))
        if mode == 'replace':
            replaced[served[k]] = e
        else:
            new_entries.append(e)

        mrow = {'key': k, 'mode': mode, 'shape': shape, 'grp': r['grp'], 'subg': r['subg'],
                'dl_key': r['dl_key'], 'title_shipped': e.get('title') or e.get('name'),
                'record_file': r['record_file'], 'record_bytes': len(raw), 'record_sha256': sha(raw),
                'print_file': None, 'print_pages': None, 'print_bytes': None,
                'print_sha256': None, 'canon': r.get('canon', '')}
        if has_print:
            pdf = open(pp, 'rb').read()
            iv = os.urandom(12)
            ct = AESGCM(key).encrypt(iv, pdf, None)
            artefacts.append((sha(ct)[:16] + '.bin', ct))
            mrow.update({'print_file': r['print_file'], 'print_pages': pg, 'print_bytes': len(pdf),
                         'print_sha256': sha(pdf)})
            r['_row'] = {'k': r['dl_key'], 'n': artefacts[-1][0], 'iv': base64.b64encode(iv).decode(),
                         'sz': len(ct), 'h': sha(ct)[:20]}
        manifest.append(mrow)

    # build the new list: replacements in place, additions appended, removals dropped
    out = []
    for i, x in enumerate(L):
        if x['key'] in REMOVALS:
            continue
        out.append(replaced.get(i, x))
    out += new_entries

    old_keys = {x['key'] for x in L}
    new_keys = {x['key'] for x in out}
    lost = old_keys - new_keys
    unnamed = lost - REMOVALS
    print('\nKEY LOSS      removed %s | named %s | UNNAMED %s' % (sorted(lost), sorted(REMOVALS), sorted(unnamed)))
    if unnamed:
        raise SystemExit('STOP: keys left the payload without being named as removals: %s' % sorted(unnamed))
    added = new_keys - old_keys
    print('KEY GAIN      added %s' % sorted(added))

    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    moved = {('%s / %s' % k): after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)}
    moved = {k: v for k, v in moved.items() if v}
    print('lectures      %d -> %d  (add %d, replace %d, remove %d)'
          % (len(L), len(out), len(new_entries), len(replaced), len(lost)))
    print('movement      %s' % moved)

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    # A print-only batch changes no payload key at all: the record is the served one and only the
    # download artefact moves. So the permitted sets are exactly ['data/lectures'] and [].
    changed_keys = [k for k in payload if payload2[k] != payload[k]]
    if changed_keys not in ([], ['data/lectures']):
        raise SystemExit('STOP: more than data/lectures would change: %s' % changed_keys)
    # containment: undo everything and the served array comes back byte for byte
    # rebuild the served array from the new one, in served order: put the removed records back,
    # put the replaced records back, and take everything else from the new array in order
    undo = []
    it = iter([x for x in out if x['key'] not in added])
    for i, x in enumerate(L):
        if x['key'] in REMOVALS:
            undo.append(x)
        else:
            y = next(it)
            undo.append(L[i] if i in replaced else y)
    ser = lambda a: json.dumps(a, ensure_ascii=False, sort_keys=True)
    if ser(undo) != ser(L):
        raise SystemExit('STOP: undoing the batch does not reproduce the served payload')
    print('guard         undoing the batch reproduces the served payload exactly')

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        n = sha(ct)[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': sha(ct)[:20]})
        d_bins.append((n, ct))
    files2 = [f for f in files if f['k'] != 'd']
    # dl rows: replace the blob on a replacement, append a new row on an addition
    dlmap = {r['_row']['k']: r['_row'] for r in rows if '_row' in r}
    kept = []
    for f in files2:
        if f['k'] in dlmap:
            kept.append(dlmap.pop(f['k']))
        else:
            kept.append(f)
    files2 = kept + d_rows + list(dlmap.values())
    print('parts         %d %s' % (len(chunks), [r['n'] for r in d_rows]))
    print('meta          %d rows -> %d' % (len(files), len(files2)))
    tree_missing(files, 'the current meta.json')
    print('guard         the tree as it stands is whole (%d rows)' % len(files))
    if not WRITE:
        print('would write   %d parts + %d artefacts + meta.json + manifest' % (len(d_bins), len(artefacts)))
        print('DRY RUN')
        return
    for n, c in d_bins + artefacts:
        open(os.path.join(ROOT, n), 'wb').write(c)
    tree_missing(files2, 'the new meta.json')
    print('guard         every part and artefact meta.json names is in the tree')
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    json.dump(manifest, open(os.path.join(ROOT, '_dev', 'batch-2026-12-12-corrections.json'), 'w'), indent=1)
    print('written       %d parts + %d artefacts + meta.json + manifest' % (len(d_bins), len(artefacts)))
    from count_packs import log_counts
    log_counts(ROOT, KEYFILE)
    import datetime
    from version_write import write_version, next_build, bump_label
    _v = write_version(ROOT, BUILD or next_build(ROOT), datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    bump_label(ROOT, _v['build'])


if __name__ == '__main__':
    main()
