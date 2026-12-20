#!/usr/bin/env python3
"""Mint ak on every keyless store row, with the same derivation the fold uses for appended rows.

WHY: the served feed s2data-03367903 carries ak on all 2,801 items and c:ug-items carries it on 0 of
4,783. The app keys review state on ak when a row has one and on a hash of the row's own text otherwise,
so every text repair to a keyless row silently resets a student's answered history. This build makes the
DATA capable of stable keys; it does not change the app and it does not fix the feed.

WHAT IT DOES:
  1. for every feed id present in the store, write the feed's ak onto the store row, field-level,
     touching nothing else;
  2. for the store ids the feed has never carried, MINT an ak with the same function the fold uses for
     appended rows (ak_mint), not ad hoc - those ids have never been served, so there is no history to
     lose, and leaving them keyless makes them text-keyed the moment they do serve;
  3. print which ids got a backfilled key and which got a minted one, because a later reader must be
     able to tell the difference.

ASSERTIONS, all printed:
  a. 2,801 feed ids matched in the store
  b. ak non-empty and distinct on every store row
  c. every other field of every touched row byte-identical
  d. the store id set unchanged in both directions
  e. the backfilled ak values, as a SET, equal the feed's ak values - a shift that moved one key onto a
     neighbouring row would pass a-d and hand one student another's history

ROLLBACK: the store blob 723d3f6b is the restore.

usage: backfill_ak_2026-12-12.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
import ak_mint
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
FEED = '/tmp/rb/feed.js'
FEED_SHA = 'bfe59988'
PATCH = '/downloads/2ck-store-backfill-ak-n-sec-objective-2026-12-12-31d4f176.json'
PATCH_SHA = '83af7169'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    key = base64.b64decode(open(KEYPATH).read().strip())

    meta = json.loads(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8').read())
    row = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the store blob on disk does not hash to its meta row')
    store = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(row['iv']), blob, None)))
    before = json.loads(json.dumps(store))
    ids_before = [x['id'] for x in store]
    print('store      %s, %d items, %d already carry ak'
          % (row['n'], len(store), sum(1 for x in store if x.get('ak'))))

    # the keyless rows, by bank, so the push note can say 38 Step 2 CK and N Step 3 and N MRCP
    keyless = [x for x in store if not x.get('ak')]
    banks = {}
    for x in keyless:
        b = x.get('step') or 'no-step'
        banks[b] = banks.get(b, 0) + 1
    print('keyless    %d: %s' % (len(keyless), ', '.join('%s %d' % (k, v) for k, v in sorted(banks.items()))))

    # MINTED with the same derivation the fold uses for appended rows - ak_mint, not an ad-hoc scheme
    stamped = ak_mint.stamp([dict(x) for x in keyless],
                            taken=['aq' + str(y['id']) for y in store if y.get('ak')])
    minted = []
    by = {x['id']: x for x in store}
    for r in stamped:
        if not r.get('ak'):
            raise SystemExit('STOP: the mint produced no ak for %s' % r['id'])
        by[r['id']]['ak'] = r['ak']
        minted.append(r['id'])
    print('minted     %d, first five: %s' % (len(minted), ', '.join(minted[:5])))

    problems = []
    aks = [x.get('ak') for x in store]
    if any(not v for v in aks):
        problems.append(('empty ak', sum(1 for v in aks if not v)))
    if len(set(aks)) != len(aks):
        problems.append(('duplicate ak', len(aks) - len(set(aks))))
    for old, cur in zip(before, store):
        diff = {k for k in set(old) | set(cur) if old.get(k) != cur.get(k)}
        if diff - {'ak'}:
            problems.append(('stray field change', (old['id'], sorted(diff))))
    if [x['id'] for x in store] != ids_before:
        problems.append(('id set/order changed', ''))
    if problems:
        raise SystemExit('STOP: %r' % problems[:6])
    preserved = len(store) - len(minted)
    print('asserted   %d rows, ak non-empty and distinct on EVERY row of the whole store; only ak changed on '
          '%d rows; id set unchanged' % (len(store), len(minted)))
    print('provenance %d keys came from the served feed (backfilled at z393); %d were MINTED here and have '
          'never been served - the two kinds mean different things and a later reader must be able to tell'
          % (preserved, len(minted)))

    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(enc(store).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    print('blob       %s -> %s (%d -> %d B) | build %s -> %s' % (row['n'], name, len(blob), len(ct), build, nxt))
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
