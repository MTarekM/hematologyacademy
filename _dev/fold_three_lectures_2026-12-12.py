#!/usr/bin/env python3
"""Three lecture replacements by key, field-level, into data/lectures.LECTURES.

WHY FIELD-LEVEL AND NOT A WHOLE-RECORD REPLACE: the payloads carry ten fields
(key,title,audience,current,props,objectives,sections,check,refs,version) and the served
records carry twelve - grp and subg are the other two. A whole-record replace would drop
both and the lecture would fall out of its group into whatever the reader assigns to an
entry with no group. A fold is field-preserving unless a removal is recorded.

CONTAINMENT: the payload is re-serialised first and asserted byte-identical to the bytes
that were decrypted, so any later difference is attributable to this edit; every other
top-level key in the payload is then asserted byte-identical after the edit, and every
untouched lecture record likewise.

NOTHING TAKEN AWAY, per key: every question, objective and section title the served record
carried is asserted still present in the replacement, by text.

usage: fold_three_lectures_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

THREE = [
    ('/downloads/periopanticoag-v2-3b29234d.json', 'b9bdf08c', 'periopanticoag', None),
    ('/downloads/poems-v1-1cb0dd6d.json', 'dc431e31', 'poems', None),
    ('/downloads/photopheresis-v1-9f1bfb2f.json', 'f2acaa8b', 'photopheresis', None),
    ('/downloads/inheritedthrombocytopenia-v1-1643df5b.json', 'ad63135c', 'inheritedthrombocytopenia', None),
]
SKIPPED = [
    ('scd-pain', 'payload carries the lecture shape, the served row carries figs/figsNote/sourceRecord/sub/srcs'),
    ('scd-stroke', 'same: a replace would drop figures, a merge would leave figures beside sections that no longer match'),
    ('scd-heart-kidney', 'same'),
    ('tdt', 'same'),
    ('platelet-transfusion', 'same'),
]
REQUIRED = ('key', 'title', 'audience', 'current', 'props', 'objectives', 'sections', 'check', 'refs', 'version')
PRESERVE = ('grp', 'subg')


def load():
    out = []
    for path, want, key, ver in THREE:
        b = open(path, 'rb').read()
        got = hashlib.sha256(b).hexdigest()
        if not got.startswith(want):
            raise SystemExit('STOP: %s is sha %s, expected %s' % (path, got[:8], want))
        rec = json.loads(b)
        missing = [f for f in ('key', 'sections') if f not in rec]
        if missing:
            raise SystemExit('STOP: %s carries no %r' % (path, missing))
        if rec['key'] != key or (ver is not None and rec['version'] != ver):
            raise SystemExit('STOP: %s is key %r version %r, expected %r %r' % (path, rec['key'], rec['version'], key, ver))
        out.append((os.path.basename(path), got, rec))
    return out


def read_d(key):
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    rows = [x for x in meta['files'] if x['k'] == 'd']
    cat = b''.join(AESGCM(key).decrypt(base64.b64decode(x['iv']), open(os.path.join(ROOT, x['n']), 'rb').read(), None)
                   for x in rows)
    text = gzip.decompress(cat).decode('utf-8')
    return meta, rows, text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    key = base64.b64decode(open(KEYPATH).read().strip())
    payloads = load()
    print('payloads   %d, shas verified: %s' % (len(payloads), ', '.join('%s %s' % (r['key'], s[:8]) for _, s, r in payloads)))

    meta, drow, text = read_d(key)
    D = json.loads(text)
    if enc(D) != text:
        raise SystemExit('STOP: the payload does not re-serialise byte-identically; containment cannot be proved')
    print('containment the whole payload re-serialises byte-identical to what was decrypted (%d B, %d keys)' % (len(text), len(D)))
    L = D['data/lectures']['LECTURES']
    before = json.loads(json.dumps(L))
    print('served     LECTURES %d records, %d distinct keys, %d d rows forming one gzip stream' % (len(L), len({r['key'] for r in L}), len(drow)))

    idx = {}
    appends = []
    for k in [p[2]['key'] for p in payloads]:
        hits = [i for i, r in enumerate(L) if r['key'] == k]
        if len(hits) == 1:
            idx[k] = hits[0]
        elif len(hits) == 0:
            appends.append(k)
            print('  %-26s absent from the served LECTURES - APPEND' % k)
        else:
            raise SystemExit('STOP: %r appears %d times in the served LECTURES' % (k, len(hits)))
    print('plan       %d replace by key, %d append: %s' % (len(idx), len(appends), ', '.join(appends)))
    for k, why in SKIPPED:
        print('SKIPPED    %-22s held, not folded: %s' % (k, why))
    print('SKIPPED    %d record(s) held - %d is NOT the nine' % (len(SKIPPED), len(before) + len(appends)))

    problems = []
    for _, _, rec in payloads:
        k = rec['key']
        if k not in idx:
            L.append(rec)
            print('  %-26s APPENDED, %d sections' % (k, len(rec.get('sections') or [])))
            continue
        served = L[idx[k]]
        merged = dict(served)
        changed = []
        for f, v in rec.items():
            if enc(served.get(f)) != enc(v):
                changed.append(f)
            merged[f] = v
        kept = [f for f in served if f not in rec]
        for f in PRESERVE:
            if f not in merged:
                problems.append(('field lost', '%s: %r would be dropped' % (k, f)))
        # nothing taken away
        for fld, ident in (('check', 'q'), ('objectives', None), ('sections', 'title')):
            old = served.get(fld) or []
            new = rec.get(fld) or []
            if ident:
                oldset = [x.get(ident) for x in old]
                newset = [x.get(ident) for x in new]
                gone = [x for x in oldset if x not in newset]
            else:
                gone = [x for x in old if x not in new]
            print('  %-16s %-11s %d -> %d, removed %d' % (k, fld, len(old), len(new), len(gone)))
            if gone:
                problems.append(('taken away', '%s %s: %r' % (k, fld, gone[:2])))
        print('  %-16s version %s -> %s; fields changed %d (%s); preserved from the served row: %s'
              % (k, served.get('version'), rec.get('version'), len(changed), ', '.join(changed), ', '.join('%s=%r' % (f, served[f]) for f in kept)))
        L[idx[k]] = merged

    keys = [r['key'] for r in L]
    if len(L) != len(before) + len(appends):
        problems.append(('count', '%d -> %d, a replacement must not change the count' % (len(before), len(L))))
    if len(set(keys)) != len(keys):
        problems.append(('duplicate keys', sorted({k for k in keys if keys.count(k) > 1})[:5]))
    norm = {}
    for r in L:
        n = str(r['key']).strip().lower()
        if n in norm:
            problems.append(('normalised collision', '%r and %r' % (norm[n], r['key'])))
        norm[n] = r['key']
    for _, _, rec in payloads:
        c = keys.count(rec['key'])
        print('EXACTLY ONCE  %-16s appears %d time(s) in LECTURES after the fold' % (rec['key'], c))
        if c != 1:
            problems.append(('touched key count', rec['key']))
    touched = {p[2]['key'] for p in payloads}
    kept_map = {r['key']: r for r in before if r['key'] not in touched}
    for r in L:
        if r['key'] in touched:
            continue
        if enc(r) != enc(kept_map[r['key']]):
            problems.append(('untouched record changed', r['key']))
    if problems:
        raise SystemExit('STOP: %r' % problems[:6])
    print('asserted   %d -> %d records, %d distinct keys, %d touched keys once each, no case or whitespace collision, every untouched record byte-identical' % (len(before), len(L), len(set(keys)), len(payloads)))

    D2 = dict(D)
    D2['data/lectures'] = {'LECTURES': L}
    for k in D:
        if k != 'data/lectures' and enc(D2[k]) != enc(D[k]):
            raise SystemExit('STOP: payload key %r changed' % k)
    print('containment every other payload key byte-identical after the edit (%d keys)' % (len(D) - 1))

    if not a.write:
        print('\ndry run: nothing written')
        return 0

    body = gzip.compress(enc(D2).encode(), mtime=0)
    print('repacked   %d B of JSON -> %d B gzip, split back into %d parts' % (len(enc(D2)), len(body), len(drow)))
    n = len(drow)
    size = -(-len(body) // n)
    parts = [body[i * size:(i + 1) * size] for i in range(n)]
    for row, part in zip(drow, parts):
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, part, None)
        name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
        open(os.path.join(ROOT, name), 'wb').write(ct)
        row.update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()})
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    label = 'z398'
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    cur = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html.replace('content="%s"' % cur, 'content="%s"' % label))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = re.sub(r"const BUILD = 'z\d+';", "const BUILD = '%s';" % label, sw)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    ver = {'build': label, 'entry': re.sub(r'^\./', '', re.search(r'ha-entry" content="([^"]+)"', html).group(1)), 'at': at}
    for f in ('version.json', 'build.json'):
        open(os.path.join(ROOT, f), 'w', encoding='utf-8').write(enc(ver))
    print('label      index.html %s -> %s, sw.js BUILD, version.json and build.json all %s, entry %s' % (cur, label, label, ver['entry']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
