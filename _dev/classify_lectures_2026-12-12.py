#!/usr/bin/env python3
"""Classify the lecture payload by the patient the lecture treats, and publish it.

Rules applied (the lane's rule, stated by the parent):
  * the subtab follows the patient, not the discipline: a lecture whose criteria, doses and
    thresholds are a child's goes to Paediatric haematology even when the disease is classical;
  * a transplant complication goes to Transplant;
  * under Adult, Classical is non-malignant non-transplant, Malignant is leukaemias, lymphomas,
    myelomas, Transplant is the transplant episode and its complications;
  * nothing is renamed at the top level and nothing is forced: an entry that fits nowhere is left
    where it is and reported.

Encoded as grp (top level) + subg (second level), which is the shape the served app already groups
by: qi() groups the payload by grp, then by subg. No code change is needed for the data to land in
the right place.

usage: classify_lectures_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
CAP = 6982822
WRITE = '--write' in sys.argv

ADULT = 'Adult haematology'
PAED = 'Paediatric haematology'
GENP = 'General paediatrics'

CLASSICAL = ['aa', 'aha', 'anaemia', 'aps', 'b12folate', 'chronic-neutropenia', 'dic', 'g6pd',
             'haemophilia', 'hbc', 'hbe', 'hit', 'iron', 'iron-overload', 'itp', 'plateletfunction',
             'pnh', 'sickle', 'spherocytosis', 'thalassaemia', 'transfusion', 'ttp', 'vte',
             'warm-aiha', 'warmaiha', 'neutropenicsepsis',
             'haemophilia-wfh', 'iron-overload-transfusional', 'methemoglobinemia', 'neutropenic-fever',
             'platelet-transfusion', 'red-cell-thresholds', 'scd-heart-kidney', 'scd-pain', 'scd-stroke',
             'tdt', 'thrombophilia-testing']
MALIGNANT = ['all', 'aml', 'apl', 'alamyloid', 'amyloidosis', 'burkitt', 'castleman', 'cll', 'cml',
             'ctcl', 'cutaneouslymphoma', 'dlbcl', 'fl', 'hcl', 'histiocytes', 'hodgkin', 'kaposi',
             'lbl', 'leukostasis', 'mastocytosis', 'mcl', 'mds', 'mgus', 'mpn', 'myelofibrosis',
             'myeloma', 'mzl', 'nlphl', 'pcnsl', 'ptcl', 'tls', 'wm', 'eosinophiliamastocytosis']
TRANSPLANT = ['agvhd', 'cgvhd', 'conditioning', 'cord', 'engraftment', 'gsource', 'cmv', 'vod', 'ptld']
PAEDIATRIC = ['hdfn', 'ibmf', 'neutropenia', 'paediatric-itp', 'paediatricall', 'paediatricbnhl',
              'paediatrichl', 'paediatricscd', 'paedtransfusion', 'vwd']
GENERAL_PAEDS = ['paediatriccardio', 'paediatricendo', 'paediatricgastro', 'paediatricid',
                 'paediatricneph', 'paediatricresp', 'neonatology']
OUTSIDE = ['note-mrcp1-cardiology', 'note-step1-immunology']


def main():
    key = base64.b64decode(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    parts = b''
    for r in files:
        if r['k'] == 'd':
            parts += AESGCM(key).decrypt(base64.b64decode(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None)
    payload = json.loads(gzip.decompress(parts))
    L = payload['data/lectures']['LECTURES']
    print('lectures      %d' % len(L))

    want = {}
    for k in CLASSICAL:
        want[k] = (ADULT, 'Classical')
    for k in MALIGNANT:
        want[k] = (ADULT, 'Malignant')
    for k in TRANSPLANT:
        want[k] = (ADULT, 'Transplant')
    for k in PAEDIATRIC:
        want[k] = (PAED, '')
    for k in GENERAL_PAEDS:
        want[k] = (GENP, '')

    out = []
    moved = []
    unknown = []
    for x in L:
        k = x['key']
        y = dict(x)
        if k in want:
            g, s = want[k]
            if y.get('grp') != g or (y.get('subg') or '') != s:
                moved.append((k, y.get('grp'), y.get('subg'), g, s))
            y['grp'] = g
            y['subg'] = s
        elif x.get('grp') in ('PACES', 'Guidelines'):
            pass
        elif k in OUTSIDE:
            pass
        else:
            unknown.append(k)
        out.append(y)

    print('placed        %d lectures into %d subtabs' % (len(want), 5))
    print('moved         %d records changed (label or subg)' % len(moved))
    print('untouched     %d (PACES %d, Guidelines %d, outside the five %d)'
          % (len(L) - len(want), sum(1 for x in L if x.get('grp') == 'PACES'),
             sum(1 for x in L if x.get('grp') == 'Guidelines'), len(OUTSIDE)))
    print('unknown keys  %s' % (unknown or 'none'))
    if unknown:
        raise SystemExit('STOP: %d keys were not classified' % len(unknown))

    c = collections.Counter((y.get('grp'), y.get('subg') or '') for y in out)
    print()
    for (g, s), n in sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0]))):
        print('   %-24s %-12s %3d' % (g, s or '-', n))
    print('   TOTAL %d' % sum(c.values()))

    payload2 = dict(payload)
    payload2['data/lectures'] = dict(payload['data/lectures'])
    payload2['data/lectures']['LECTURES'] = out
    changed = [k for k in payload if payload2[k] != payload[k]]
    print()
    print('payload keys changed: %s' % changed)
    if changed != ['data/lectures']:
        raise SystemExit('STOP: more than data/lectures would change')

    body = json.dumps(payload2, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(body, 9)
    chunks = [gz[i:i + CAP] for i in range(0, len(gz), CAP)]
    d_rows, d_bins = [], []
    for p in chunks:
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, p, None)
        name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        d_rows.append({'k': 'd', 'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                       'h': hashlib.sha256(ct).hexdigest()[:20]})
        d_bins.append((name, ct))
    print('payload       %d B json -> %d B gzip(9), %d parts %s' % (len(body), len(gz), len(chunks), [r['n'] for r in d_rows]))
    files2 = [f for f in files if f['k'] != 'd'] + d_rows
    meta2 = {'v': meta.get('v'), 'files': files2}
    print('meta          %d rows -> %d' % (len(files), len(files2)))

    if not WRITE:
        print('DRY RUN')
        return
    for name, ct in d_bins:
        with open(os.path.join(ROOT, name), 'wb') as fh:
            fh.write(ct)
    with open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta2, fh, ensure_ascii=False, separators=(',', ':'))
    print('written       %d parts + meta.json' % len(d_bins))


if __name__ == '__main__':
    main()
