#!/usr/bin/env python3
"""Publish six recovered lectures, each with its print, and pull the short lines record they replace.

usage: publish_lectures_five_2026-12-12.py --csv FILE [--write]

Every row is checked against Drive-verified bytes before a byte is written: record bytes and sha,
print sha, page count and size, the key and the group. One pull runs in the same payload write.
"""
import base64, collections, csv, gzip, hashlib, json, os, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
CSVF = sys.argv[sys.argv.index('--csv') + 1]
PULL = ['methemoglobinemia']
BUILDER = ('canonical print builder', '8e3741af0357d441eb61b5c8d8a49781250827316803a067f6868fb33caeac59')
LECTURE_FIELDS = {'audience', 'check', 'current', 'key', 'objectives', 'props', 'refs', 'sections', 'title'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pages(p):
    out = subprocess.run(['pdfinfo', p], capture_output=True, text=True).stdout
    return int(out.split('Pages:')[1].split()[0])


def tree_missing(rows, what):
    missing = [f['n'] for f in rows if f['k'] == 'd' and not os.path.exists(os.path.join(ROOT, f['n']))]
    missing += [f['k'] for f in rows if f['k'].startswith('dl:') and not os.path.exists(os.path.join(ROOT, f['n']))]
    if missing:
        raise SystemExit('STOP: %s names files that are not in the tree: %s' % (what, missing))


def main():
    rows = list(csv.DictReader(open(CSVF, encoding='utf-8')))
    print('rows          %d' % len(rows))
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    have = {f['k'] for f in files}
    plain = b''
    for r in files:
        if r['k'] == 'd':
            plain += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    payload = json.loads(gzip.decompress(plain))
    L = payload['data/lectures']['LECTURES']
    served = {x['key']: i for i, x in enumerate(L)}
    print('lectures      %d' % len(L))

    entries, artefacts, manifest = [], [], []
    for r in rows:
        k = r['key']
        raw = open('/downloads/' + r['record_file'], 'rb').read()
        if len(raw) != int(r['record_bytes']) or sha(raw) != r['record_sha256']:
            raise SystemExit('STOP: %s record is %d B sha %s, not the row' % (k, len(raw), sha(raw)[:16]))
        rec = json.loads(raw)
        if isinstance(rec, list):
            rec = rec[0]
        if set(rec) not in (LECTURE_FIELDS, LECTURE_FIELDS | {'grp', 'subg'}):
            raise SystemExit('STOP: %s carries keys %s, not the lecture shape' % (k, sorted(rec)))
        if 'grp' in rec and (rec['grp'], rec['subg']) != (r['grp'], r['subg']):
            raise SystemExit('STOP: %s declares %r / %r, the row says %r / %r'
                             % (k, rec['grp'], rec['subg'], r['grp'], r['subg']))
        if rec.get('key') != k:
            raise SystemExit('STOP: %s declares key %r' % (k, rec.get('key')))
        secs = rec.get('sections') or []
        if len(secs) < 8 or any(not (s.get('lines') or s.get('blocks')) for s in secs):
            raise SystemExit('STOP: %s has %d sections or an empty one' % (k, len(secs)))
        if k in served:
            raise SystemExit('STOP: %s is already served' % k)
        if r['dl_key'] in have:
            raise SystemExit('STOP: %s is already published' % r['dl_key'])
        pp = '/downloads/' + r['print_file']
        if not os.path.exists(pp) or sha(open(pp, 'rb').read()) != r['print_sha256']:
            raise SystemExit('STOP: %s print sha does not match the row' % k)
        pg = pages(pp)
        if pg != int(r['print_pages']) or os.path.getsize(pp) != int(r['print_bytes']):
            raise SystemExit('STOP: %s print is %d pages %d B, row says %s %s'
                             % (k, pg, os.path.getsize(pp), r['print_pages'], r['print_bytes']))

        e = dict(rec)
        e['grp'] = r['grp']
        e['subg'] = r['subg']
        if r['title_override']:
            e['title'] = r['title_override']
        print('%-26s record %6d B ok, %2d sections | print %-52s %2d pages ok | %s / %s | title %d chars%s'
              % (k, len(raw), len(secs), os.path.basename(pp), pg, r['grp'], r['subg'], len(e['title']),
                 ' (TRIMMED)' if r['title_override'] else ''))
        entries.append(e)

        pdf = open(pp, 'rb').read()
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, pdf, None)
        artefacts.append((sha(ct)[:16] + '.bin', ct))
        manifest.append({'key': k, 'grp': r['grp'], 'subg': r['subg'], 'dl_key': r['dl_key'],
                         'title_shipped': e['title'], 'title_from_record': rec['title'],
                         'record_file': r['record_file'], 'record_drive_id': r['record_drive_id'],
                         'record_bytes': len(raw), 'record_sha256': sha(raw),
                         'print_file': r['print_file'], 'print_drive_id': r['print_drive_id'],
                         'print_pages': pg, 'print_bytes': len(pdf), 'print_sha256': sha(pdf),
                         'builder': BUILDER[0], 'builder_sha256': BUILDER[1]})
        r['_row'] = {'k': r['dl_key'], 'n': artefacts[-1][0], 'iv': base64.b64encode(iv).decode(),
                     'sz': len(ct), 'h': sha(ct)[:20]}

    # the pull
    for p in PULL:
        if p not in served:
            raise SystemExit('STOP: %s is not served, nothing to pull' % p)
        old = L[served[p]]
        print('%-26s PULL  index %d, %r, %s / %s, %d sections'
              % (p, served[p], old.get('title'), old.get('grp'), old.get('subg'), len(old.get('sections') or [])))
        if [f for f in files if f['k'].startswith('dl:') and p in f['k'].lower()]:
            raise SystemExit('STOP: %s has dl: rows; the pull would orphan them' % p)

    out = [x for x in L if x['key'] not in PULL] + entries
    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    moved = {('%s / %s' % k): after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)}
    moved = {k: d for k, d in moved.items() if d}
    print('\nlectures      %d -> %d  (add %d, pull %d)' % (len(L), len(out), len(entries), len(PULL)))
    print('movement      %s' % moved)
    want = collections.Counter()
    for r in rows:
        want['%s / %s' % (r['grp'], r['subg'])] += 1
    for p in PULL:
        old = L[served[p]]
        want['%s / %s' % (old.get('grp'), old.get('subg') or '')] -= 1
    want = {k: v for k, v in want.items() if v}
    if moved != want:
        raise SystemExit('STOP: group movement %s is not the batch %s' % (moved, want))

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    changed = [k for k in payload if payload2[k] != payload[k]]
    if changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')
    # containment: undo the adds and re-insert the pulled record at its own index
    back = [x for x in out if x['key'] not in {r['key'] for r in rows}]
    for p in PULL:
        back.insert(served[p], L[served[p]])
    ser = lambda a: json.dumps(a, ensure_ascii=False, sort_keys=True)
    if ser(back) != ser(L):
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
    files2 = [f for f in files if f['k'] != 'd'] + d_rows + [r['_row'] for r in rows]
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
    json.dump(manifest, open(os.path.join(ROOT, '_dev', 'lectures-six-2026-12-12.json'), 'w'), indent=1)
    print('written       %d parts + %d artefacts + meta.json + manifest' % (len(d_bins), len(artefacts)))


if __name__ == '__main__':
    main()
