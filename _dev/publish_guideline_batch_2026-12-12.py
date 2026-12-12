#!/usr/bin/env python3
"""Publish the classical guideline batch: ten pages, each with its print, in one payload write.

Every row is checked against the lane's CSV before a byte is written: record bytes and sha, print sha and
page count, the key and the group, and the seven-key shape a served guideline page carries.

usage: publish_guideline_batch_2026-12-12.py --csv FILE [--write]
"""
import base64, collections, csv, glob, gzip, hashlib, json, os, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
CSVF = sys.argv[sys.argv.index('--csv') + 1] if '--csv' in sys.argv else '/downloads/classical-guidelines-batch-221b1ba3.csv'
BUILDER = ('mkprint-2026-12-12-v8.py',
           'b74f625eb4325b250e6f4b8c2fe457a2aedb702493ac6af264ff027461f50b58')
SHAPE = {'grp', 'key', 'name', 'sections', 'srcs', 'sub', 'subg'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tree_missing(rows, what):
    """Every part and every dl: artefact meta.json names must exist in the tree."""
    missing = [f['n'] for f in rows if f['k'] == 'd' and not os.path.exists(os.path.join(ROOT, f['n']))]
    missing += [f['k'] for f in rows if f['k'].startswith('dl:') and not os.path.exists(os.path.join(ROOT, f['n']))]
    if missing:
        raise SystemExit('STOP: %s names files that are not in the tree: %s' % (what, missing))


def pages(p):
    out = subprocess.run(['pdfinfo', p], capture_output=True, text=True).stdout
    return int(out.split('Pages:')[1].split()[0])


def main():
    rows = list(csv.DictReader(open(CSVF, encoding='utf-8')))
    print('rows          %d' % len(rows))
    prints = {sha(open(p, 'rb').read()): p for p in glob.glob('/downloads/print-*.pdf')}

    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    have = {f['k'] for f in files}
    parts = b''
    for r in files:
        if r['k'] == 'd':
            parts += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    payload = json.loads(gzip.decompress(parts))
    L = payload['data/lectures']['LECTURES']
    print('lectures      %d' % len(L))

    entries, artefacts, manifest = [], [], []
    for r in rows:
        k = r['key']
        rec_path = '/downloads/' + r['record_file']
        raw = open(rec_path, 'rb').read()
        if len(raw) != int(r['record_bytes']) or sha(raw) != r['record_sha256']:
            raise SystemExit('STOP: %s record is %d B sha %s, not the row' % (k, len(raw), sha(raw)[:16]))
        rec = json.loads(raw)
        if isinstance(rec, list):
            rec = rec[0]
        if set(rec) != SHAPE:
            raise SystemExit('STOP: %s carries keys %s, not the served shape' % (k, sorted(rec)))
        if rec.get('key') != k or rec.get('grp') != 'Guidelines':
            raise SystemExit('STOP: %s declares key %r grp %r' % (k, rec.get('key'), rec.get('grp')))
        secs = rec.get('sections') or []
        if not secs or any(not (s.get('lines') or s.get('blocks')) for s in secs):
            raise SystemExit('STOP: %s has an empty section' % k)
        if any(x.get('key') == k for x in L):
            raise SystemExit('STOP: %s is already served' % k)
        if r['dl_key'] in have:
            raise SystemExit('STOP: %s is already published' % r['dl_key'])
        pp = prints.get(r['print_sha256'])
        if not pp:
            raise SystemExit('STOP: no attached print matches %s (%s)' % (k, r['print_sha256'][:16]))
        pg = pages(pp)
        if pg != int(r['print_pages']) or os.path.getsize(pp) != int(r['print_bytes']):
            raise SystemExit('STOP: %s print is %d pages %d B, row says %s %s'
                             % (k, pg, os.path.getsize(pp), r['print_pages'], r['print_bytes']))
        print('%-16s record %6d B ok, %2d sections | print %-42s %2d pages ok | subg %s'
              % (k, len(raw), len(secs), os.path.basename(pp), pg, r['subcategory']))

        e = dict(rec)
        e['grp'] = 'Guidelines'
        e['subg'] = r['subcategory']
        entries.append(e)

        pdf = open(pp, 'rb').read()
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, pdf, None)
        name = sha(ct)[:16] + '.bin'
        artefacts.append((name, ct))
        manifest.append({'key': k, 'subg': r['subcategory'], 'dl_key': r['dl_key'],
                         'record_bytes': len(raw), 'record_sha256': sha(raw),
                         'print_file': os.path.basename(pp), 'print_pages': pg,
                         'print_bytes': len(pdf), 'print_sha256': sha(pdf),
                         'builder': BUILDER[0], 'builder_sha256': BUILDER[1]})
        r['_row'] = {'k': r['dl_key'], 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                     'h': sha(ct)[:20]}

    out = list(L) + entries
    before = collections.Counter((x.get('grp'), x.get('subg') or '') for x in L)
    after = collections.Counter((x.get('grp'), x.get('subg') or '') for x in out)
    moved = {k: after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)}
    moved = {k: d for k, d in moved.items() if d}
    print('\nlectures      %d -> %d' % (len(L), len(out)))
    print('movement      %s' % {('%s / %s' % k): v for k, v in moved.items()})
    expect = collections.Counter((r['subcategory'],) for r in rows)
    if {k[1]: v for k, v in moved.items()} != {s: n for (s,), n in expect.items()}:
        raise SystemExit('STOP: subgroup movement is not the batch')
    if any(k[0] != 'Guidelines' for k in moved):
        raise SystemExit('STOP: a group outside Guidelines moved')

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    changed = [k for k in payload if payload2[k] != payload[k]]
    if changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')
    back = dict(payload2)
    back['data/lectures'] = dict(payload2['data/lectures'])
    back['data/lectures']['LECTURES'] = L
    if json.dumps(back, ensure_ascii=False, sort_keys=True) != json.dumps(payload, ensure_ascii=False, sort_keys=True):
        raise SystemExit('STOP: removing the batch does not reproduce the served payload')
    print('guard         removing the batch reproduces the served payload exactly')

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
    # BEFORE THE WRITE: the tree we are adding to must already be whole.
    tree_missing(files, 'the current meta.json')
    print('guard         the tree as it stands is whole (%d rows)' % len(files))
    if not WRITE:
        print('would write   %d parts + %d artefacts + meta.json + manifest' % (len(d_bins), len(artefacts)))
        print('DRY RUN')
        return
    for n, c in d_bins + artefacts:
        open(os.path.join(ROOT, n), 'wb').write(c)
    # ARTEFACT GUARD: every part and every dl: artefact the new meta will name must exist in the tree.
    tree_missing(files2, 'the new meta.json')
    print('guard         every part and artefact meta.json names is in the tree')
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    json.dump(manifest, open(os.path.join(ROOT, '_dev', 'guideline-batch-2026-12-12.json'), 'w'), indent=1)
    print('written       %d parts + %d artefacts + meta.json + manifest' % (len(d_bins), len(artefacts)))


if __name__ == '__main__':
    main()
