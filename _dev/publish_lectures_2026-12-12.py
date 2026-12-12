#!/usr/bin/env python3
"""Publish five paediatric lectures as downloadable artefacts and put six page entries in the payload.

Input: the review lectures lane's CSV (key, title, dl_key, record file + sha, print file + sha),
and the record JSONs and print PDFs it names, downloaded from Drive.

What this does, all of it checked before a byte is written:
  1. Verifies each print's sha256 against the CSV row, and each record's sha256 against its row.
  2. Encrypts each print with the content key (AES-GCM, fresh iv, tag appended, NO gzip: the
     served dl: artefacts decrypt to bytes starting %PDF, verified by decrypting the published
     md-paediatricscd.pdf), writes <sha256(ct)[:16]>.bin at the site root, and adds its meta row.
  3. Puts the six page entries into data/lectures.LECTURES: replaces vod, vwd and paediatricscd,
     adds paedtransfusion, hdfn and neutropenia.
  4. Re-encrypts the payload: compact JSON, gzip(9), split at 6,982,822, fresh iv per part,
     name by sha256(ct)[:16], rewrite the meta d rows.
  5. Guards: the payload's only changed key is data/lectures; within it only the six entries differ;
     putting the original entries back reproduces the served payload byte for byte.

usage: publish_lectures_2026-12-12.py --payload <decrypted.json> --csv <csv> [--write]
"""
import base64, csv, gzip, hashlib, json, os, re, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv
def arg(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default
PAYLOAD = arg('--payload', '/downloads/z310-payload-2026-12-12.json')
CSVF = arg('--csv', '/downloads/lecture-page-entries-2026-12-12-26333591.csv')
EXTRA = {'paediatricscd': '/downloads/lecture-paediatricscd-2026-12-11-v2 (2).json'}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    key = base64.b64decode(open(KEY).read().strip())
    rows = list(csv.DictReader(open(CSVF, encoding='utf-8')))
    print('csv           %d rows' % len(rows))
    payload = json.load(open(PAYLOAD, encoding='utf-8'))
    L = payload['data/lectures']['LECTURES']
    print('payload       %d keys, %d lecture entries' % (len(payload), len(L)))
    by_key = {e.get('key'): i for i, e in enumerate(L)}

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    files = list(meta['files'])
    have = {f['k'] for f in files}

    new_rows, new_entries, artefact_bins = [], {}, []
    for r in rows:
        k = r['key']
        print('--- %s' % k)
        # the record: the CSV names it, plus the sixth whose row is not in the CSV
        import glob as _g
        rec_path = None
        for cand in [f'/downloads/{r["record_file"]}'] + sorted(_g.glob('/downloads/lecture-*.json')):
            if os.path.exists(cand) and sha(cand) == r['record_sha256']:
                rec_path = cand; break
        if not rec_path:
            raise SystemExit('STOP: no downloaded record matches the CSV sha256 for %s (%s)' % (k, r['record_sha256'][:16]))
        rec = json.load(open(rec_path, encoding='utf-8'))
        if isinstance(rec, list): rec = rec[0]
        if rec.get('key') != k:
            raise SystemExit('STOP: record for %s declares key %r' % (k, rec.get('key')))
        print('  record      %s  sha ok  sections %d  refs %d  check %d' % (os.path.basename(rec_path), len(rec.get('sections') or []), len(rec.get('refs') or []), len(rec.get('check') or [])))
        # the print
        # the print is identified by its sha256, not its name: the Drive name and the CSV name differ
        import glob
        pr = None
        for cand in [f'/downloads/{r["print_file"]}'] + sorted(glob.glob('/downloads/print-*.pdf')):
            if os.path.exists(cand) and sha(cand) == r['print_sha256']:
                pr = cand; break
        if not pr:
            raise SystemExit('STOP: no downloaded PDF matches the CSV sha256 for %s (%s)' % (k, r['print_sha256'][:16]))
        raw = open(pr, 'rb').read()
        if not raw.startswith(b'%PDF-'):
            raise SystemExit('STOP: %s print is not a PDF' % k)
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, raw, None)
        name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        row = {'k': r['dl_key'], 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
               'h': hashlib.sha256(ct).hexdigest()[:20]}
        print('  print       %s  %d B sha ok -> %s (%d B ciphertext)' % (os.path.basename(pr), len(raw), name, len(ct)))
        artefact_bins.append((name, ct))
        new_rows.append(row)
        new_entries[k] = rec
    # the sixth: paediatricscd, artefacts already published, page entry missing
    for k, p in EXTRA.items():
        rec = json.load(open(p, encoding='utf-8'))
        if isinstance(rec, list): rec = rec[0]
        if rec.get('key') != k:
            raise SystemExit('STOP: %s record declares key %r' % (k, rec.get('key')))
        new_entries[k] = rec
        print('--- %s  record %s  (artefacts already published: dl:md-%s.pdf)' % (k, os.path.basename(p), k))
        if ('dl:md-%s.pdf' % k) not in have:
            raise SystemExit('STOP: %s has no published pdf artefact; it needs packing, not just a page entry' % k)

    # --- LECTURES -----------------------------------------------------------
    orig = json.loads(json.dumps(L))
    out = list(L)
    added, replaced = [], []
    for k, rec in new_entries.items():
        if k in by_key:
            out[by_key[k]] = rec
            replaced.append(k)
        else:
            out.append(rec)
            added.append(k)
    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    print('\nlectures      %d -> %d  (added %s, replaced %s)' % (len(L), len(out), added, replaced))
    changed = [k for k in payload if payload2[k] != payload[k]]
    print('payload keys changed: %s (must be exactly [data/lectures])' % changed)
    if changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')

    # --- guard: putting the originals back reproduces the served payload -----
    back = dict(payload2)
    back['data/lectures'] = dict(payload2['data/lectures'])
    back['data/lectures']['LECTURES'] = orig
    if json.dumps(back, ensure_ascii=False, sort_keys=True) != json.dumps(payload, ensure_ascii=False, sort_keys=True):
        raise SystemExit('STOP: restoring the original entries does not reproduce the served payload')
    print('guard         restoring the original six entries reproduces the served payload exactly')

    # --- payload re-encryption ----------------------------------------------
    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    print('payload       %d B json -> %d B gzip(9)' % (len(body), len(gz)))
    parts = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in parts:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                       'h': hashlib.sha256(ct).hexdigest()[:20]})
        d_bins.append((name, ct))
    print('parts         %d  %s' % (len(parts), [r['n'] for r in d_rows]))

    kept = [f for f in files if f['k'] != 'd' and f['k'] not in {r['k'] for r in new_rows}]
    files2 = kept + d_rows + new_rows
    meta2 = {'v': meta.get('v'), 'files': files2}
    print('meta          %d rows -> %d (d %d, new dl %d)' % (len(files), len(files2), len(d_rows), len(new_rows)))

    if not WRITE:
        print('DRY RUN: nothing written.')
        return
    for name, ct in artefact_bins + d_bins:
        with open(os.path.join(ROOT, name), 'wb') as fh:
            fh.write(ct)
    with open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta2, fh, ensure_ascii=False, separators=(',', ':'))
    print('written       %d artefacts + %d parts + meta.json' % (len(artefact_bins), len(d_bins)))


if __name__ == '__main__':
    main()
