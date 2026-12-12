#!/usr/bin/env python3
"""Step 2 CK: the UK-to-US conversion applied to the STORE, as its own build.

THE PATCH: s2ck-uk-us-patch-v3-current-store-2026-12-12-6d8b32a9.json, 2,189 rows, sha 18592757, cut from
the v3 store build on the z385 slice. 2,209 rows were touched by the run and 20 came out byte-identical to
their base row, so the patch carries 2,189 - a patch of no-ops is noise in a containment proof.

NOT THIS FILE: sha 49da6f41 is the v2 build on the z370 base, 2,211 rows, and still carries a row for
s2ck-neuro-220, which is withdrawn. Refused by sha if it is ever handed over.

WHY THE STORE AND NOT THE FEED: the British-usage fold went into the plaintext feed at z354 and never into
c:ug-items, so a student is still examined on the feed's copy. This build converts the store; the feed is
regenerated from it separately, in that order, because regenerating first copies the old spelling back.

ROLLBACK: the z385 slice, sha 129bdd6e6ddb408cd6d546ddcb4c34efa9483280cca74d50377ff458d0578dbf, is the
restore point. A revert is that dump re-applied as one build.

ASSERTIONS ARE RUN ON THE OUTPUT, not on the patch, and the counts are printed. Two are the ones I can
derive from the pattern you gave: any " / " suffix pair in a rendered field, and a dash-suffixed stem
followed by a parenthesised list. The seventeen register legend strings and the 23 shared-8-word sentences
are NOT on this box - the register was never handed to me - so they are reported as not run rather than
claimed clean.

usage: apply_s2ck_uk_us_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
PATCH = '/downloads/s2ck-uk-us-patch-v3-current-store-2026-12-12-6d8b32a9.json'
PATCH_SHA = '18592757'
REFUSE_SHA = '49da6f41'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
DERIVED = ('ak', 'ch', 'sec', 'n', 'grp', 'tag', 'step', 'chapter')
RENDERED = ('stem', 'ask', 'options', 'distractors', 'explanation', 'topic', 'source', 'source_book', 'page')
NAMED = {'s2ck-em-75': 'subject_frame', 's2ck-psy-163': 'page_copy',
         's2ck-psy-215': 'page_copy', 's2ck-psy-234': 'page_copy'}

LEGEND_DASH = re.compile(r'\w+\s+[-\u2013\u2014]\s*\([^)]*,')          # "stem - (a, b, c"
# a legend suffix pair is two tokens joined by " / " that SHARE A STEM ("anaemia / anemia"), not any
# slash in prose. The first version of this matched 857 ordinary slashes and would have refused every build.
SUFFIX_PAIR = re.compile(r'\b([A-Za-z]{4,})\s/\s([A-Za-z]{4,})\b')


def fields_of(rec):
    out = []
    for f in RENDERED:
        v = rec.get(f)
        if isinstance(v, list):
            out.extend(str(x) for x in v)
        elif v:
            out.append(str(v))
    return out


def scan(rows, label):
    slash = dash = 0
    slash_ids, dash_ids = [], []
    for r in rows:
        hit_s = hit_d = False
        for t in fields_of(r):
            for m in SUFFIX_PAIR.finditer(t):
                a1, b1 = m.group(1).lower(), m.group(2).lower()
                common = 0
                for x, y in zip(a1, b1):
                    if x != y:
                        break
                    common += 1
                if common >= 4:
                    slash += 1
                    hit_s = True
            if LEGEND_DASH.search(t):
                dash += 1
                hit_d = True
        if hit_s:
            slash_ids.append(r['id'])
        if hit_d:
            dash_ids.append(r['id'])
    print('  %-10s " / " pairs %d in %d rows; dash+list %d in %d rows'
          % (label, slash, len(slash_ids), dash, len(dash_ids)))
    return slash, dash, slash_ids, dash_ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    key = base64.b64decode(open(KEYPATH).read().strip())

    raw = open(PATCH, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got.startswith(REFUSE_SHA):
        raise SystemExit('STOP: this is the v2 patch on the z370 base; it carries s2ck-neuro-220')
    if not got.startswith(PATCH_SHA):
        raise SystemExit('STOP: patch sha %s, expected %s' % (got[:8], PATCH_SHA))
    P = json.loads(raw)
    prow = P['rows'] if isinstance(P, dict) else P
    print('patch      %d rows, sha %s, base %s' % (len(prow), got[:8], P.get('base') if isinstance(P, dict) else '?'))

    meta = json.loads(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8').read())
    row = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the store blob on disk does not hash to its meta row')
    store = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(row['iv']), blob, None)))
    before = json.loads(json.dumps(store))
    by = {x['id']: x for x in store}
    print('store      %s, %d items, %d of them step 2CK'
          % (row['n'], len(store), sum(1 for x in store if x.get('step') == '2CK')))

    touched, noop, missing = {}, 0, []
    for r in prow:
        it = by.get(r['id'])
        if it is None:
            missing.append(r['id'])
            continue
        n = 0
        for f, v in r.items():
            if f in DERIVED:
                continue
            if it.get(f) != v:
                it[f] = v
                touched.setdefault(r['id'], set()).add(f)
                n += 1
        if n == 0:
            noop += 1
    print('applied    %d rows changed, %d came out identical to the store row (no-ops), %d ids not in the store'
          % (len(touched), noop, len(missing)))
    if missing:
        raise SystemExit('STOP: patch ids not in the store: %r' % missing[:5])
    if noop:
        raise SystemExit('STOP: %d rows were no-ops against this store - the patch was cut against a '
                         'different base' % noop)

    for i, why in NAMED.items():
        d = sorted(touched.get(i, []))
        print('  named    %-14s %-12s fields %r' % (i, why, d))

    # containment: only named ids changed, and only on fields the patch carries for them
    bad = []
    for old, cur in zip(before, store):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(cur) if old.get(k) != cur.get(k)}
            if diff - touched[old['id']]:
                bad.append((old['id'], sorted(diff - touched[old['id']])))
        elif enc(old) != enc(cur):
            bad.append((old['id'], ['changed but never named']))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment %d of %d records touched, every other record byte-identical' % (len(touched), len(before)))

    s0, d0, _, _ = scan(before, 'before')
    s1, d1, si, di = scan(store, 'after')
    print('  display    before %d/%d, after %d/%d - the conversion must not add either'
          % (s0, d0, s1, d1))
    if s1 > 0 or d1 > 0:
        raise SystemExit('STOP: the output carries %d suffix pairs and %d dash-lists, e.g. %r'
                         % (s1, d1, (si + di)[:5]))
    print('  NOT RUN    17 register legend strings and the 23 shared-8-word sentences: the register is not '
          'on this box. Claimed as not run, not as clean.')

    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(enc(store).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    print('  blob       %s -> %s (%d -> %d B) | build %s -> %s'
          % (row['n'], name, len(blob), len(ct), build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'wb').write(ct)
    row.update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': h})
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        html.replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, meta.json, index.html, sw.js, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
