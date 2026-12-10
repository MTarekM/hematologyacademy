#!/usr/bin/env python3
"""Patch the served c:ug-items part in place, with a round-trip proof first.

There is no source file that is the current generation of this part: it has been
built by successive merges, so the only artifact that is exactly current is the
served bytes. The transform proof is therefore a round trip, not reproduction:
decode the served part, re-serialize, and require the plaintext back byte for
byte. Then apply the patch to the named rows and require every other row to stay
identical and every changed row to differ only in the fields the patch names.

A field this part's schema does not carry is recorded, never added: fact_source
is on 0 of 4,388 served rows and stays branch-only.
"""
import argparse, base64, gzip, hashlib, json, os, random, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
KEYNAME = 'c:ug-items'
BRANCH_ONLY = {'fact_source'}


def get(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    return urllib.request.urlopen(req, timeout=90).read()


def dumps(items):
    return json.dumps(items, separators=(',', ':'), ensure_ascii=False).encode()


def fetch_served(key):
    meta = json.loads(get(BASE + 'meta.json?cb=%d' % random.randrange(10 ** 9)))
    row = [x for x in meta['files'] if x['k'] == KEYNAME][0]
    ct = get(BASE + row['n'] + '?cb=%d' % random.randrange(10 ** 9))
    raw = gzip.decompress(AESGCM(key).decrypt(base64.b64decode(row['iv']), ct, None))
    items = json.loads(raw)
    if dumps(items) != raw:
        raise SystemExit('REFUSED round trip lossy: %d reserialized vs %d served' % (len(dumps(items)), len(raw)))
    return meta, row, items, ct


def patch_ops(files):
    ops = []
    for f in files:
        d = json.load(open(f))
        its = d.get('items') or ([d['item']] if 'item' in d else [])
        print('patch %-52s %d item(s), sha256 %s'
              % (os.path.basename(f), len(its), hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]))
        for it in its:
            if isinstance(it.get('after'), dict):
                ops.append((it.get('target_id') or it.get('id'), dict(it['after'])))
            else:
                ch = it.get('changes') or {k: v for k, v in it.items()
                                           if k not in ('id', 'n', 'note', 'notes', 'why', 'kind', 'chapter', 'citation_gap')}
                ops.append((it['id'], dict(ch)))
    return ops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--patch', action='append', required=True)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    # A field the part's schema carries but this row does not may only be added by
    # naming it here. fact_source stays branch-only whatever is passed.
    ap.add_argument('--allow-add', action='append', default=[], metavar='FIELD')
    a = ap.parse_args()
    key = base64.b64decode(open(KEY).read().strip())
    meta, row, served, ct = fetch_served(key)
    print('served part %s, %d items, %d bytes, round trip byte-identical' % (row['n'], len(served), len(ct)))
    by = {x['id']: x for x in served}
    ops = patch_ops(a.patch)

    print('\nGATE A  every patch id is a served row')
    a_bad = [iid for iid, _ in ops if iid not in by]
    for iid in a_bad: print('  %-18s NOT SERVED' % iid)
    print('  ids not served: %d of %d' % (len(a_bad), len(ops)))

    print('\nGATE B  which named fields this part can carry')
    plan = []
    for iid, ch in ops:
        s = by.get(iid)
        if s is None: continue
        allowed = set(a.allow_add) - BRANCH_ONLY
        applied = {f: v for f, v in ch.items() if f not in BRANCH_ONLY and (f in s or f in allowed)}
        adds = sorted(f for f in applied if f not in s)
        dropped = sorted(f for f in ch if f not in applied)
        plan.append((iid, applied, dropped))
        print('  %-18s applies %d: %s%s' % (iid, len(applied), ', '.join(sorted(applied)) or 'none',
                                            '   ADDS (named in --allow-add): %s' % ', '.join(adds) if adds else ''))
        if dropped:
            print('  %-18s not carried by this part: %s' % ('', ', '.join(dropped)))
    add_fields = sorted({f for iid, ap_, _ in plan for f in ap_ if f not in by.get(iid, {})})
    add_rows = sum(1 for iid, ap_, _ in plan if any(f not in by.get(iid, {}) for f in ap_))
    print('  items that would change nothing served: %d' % sum(1 for _, p_, _ in plan if not p_))
    print('  widened: %d row(s)%s' % (add_rows, (', fields added: ' + ', '.join(add_fields)) if add_rows else ' (no field added)'))

    out = [dict(x) for x in served]
    oidx = {x['id']: x for x in out}
    touched = {}
    for iid, applied, _ in plan:
        if not applied: continue
        for f, v in applied.items():
            oidx[iid][f] = v          # patch the built copy; served rows stay pristine for comparison
        touched[iid] = sorted(applied)

    print('\nGATE C  the built part against the served rows')
    print('  rows unchanged: %d of %d, rows changed: %d' % (len(out) - len(touched), len(out), len(touched)))
    drift = [x['id'] for x in out if x['id'] not in touched and x != served[[y['id'] for y in served].index(x['id'])]]
    print('  unchanged rows that are not identical: %d %s' % (len(drift), drift[:5]))
    unnamed = 0
    for iid, applied, _ in plan:
        if not applied: continue
        o = served[[y['id'] for y in served].index(iid)]
        n_ = out[[y['id'] for y in out].index(iid)]
        diff = sorted(k for k in set(o) | set(n_) if o.get(k) != n_.get(k))
        extra = [k for k in diff if k not in touched[iid]]
        unnamed += len(extra)
        print('  %-18s differs in %s%s' % (iid, ', '.join(diff) or 'nothing', '' if not extra else '   UNNAMED: %s' % extra))

    body = dumps(out)
    gz = gzip.compress(body, 6, mtime=0)
    iv = os.urandom(12)
    ctout = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ctout).hexdigest()[:16] + '.bin'
    back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ctout, None)))
    print('\nGATE D  the built part, decrypted back')
    print('  part %s, %d bytes, %d in, %d out, order preserved %s'
          % (name, len(ctout), len(out), len(back), [x['id'] for x in back] == [x['id'] for x in out]))
    ok_back = 0
    for iid, applied, _ in plan:
        if not applied: continue
        y = [x for x in back if x['id'] == iid][0]
        if all(y.get(f) == v for f, v in applied.items()): ok_back += 1
    n_changed = sum(1 for _, p_, _ in plan if p_)
    print('  changed rows whose named fields read back as given: %d of %d' % (ok_back, n_changed))

    if a.self_test and n_changed:
        print('\nSELF TEST  one named field reverted, as a silent drop would leave it')
        # pick a field that genuinely moves, not a named field whose value equals the served one
        pick = None
        for iid_, ap_, _ in plan:
            o_ = served[[y['id'] for y in served].index(iid_)]
            for f_ in sorted(ap_):
                if o_.get(f_) != ap_[f_]:
                    pick = (iid_, f_); break
            if pick: break
        iid, f = pick
        bad = [dict(x) for x in out]
        srv = served[[y['id'] for y in served].index(iid)]
        for x in bad:
            if x['id'] == iid:
                if f in srv: x[f] = srv[f]
                else: x.pop(f, None)   # an added field dropped entirely, as a silent drop leaves it
        bb = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, AESGCM(key).encrypt(iv, gzip.compress(dumps(bad), 6, mtime=0), None), None)))
        caught = [x for x in bb if x['id'] == iid][0].get(f) != plan[[p_[0] for p_ in plan].index(iid)][1][f]
        print('  reverting %s.%s is caught by the read-back: %s' % (iid, f, caught))

    ok = (not a_bad and not drift and not unnamed and ok_back == n_changed)
    print('\nVERDICT %s' % ('PASS' if ok else 'REFUSED'))
    if not ok:
        print('nothing written'); return 1
    if a.write:
        open(os.path.join('/tmp/hpush', name), 'wb').write(ctout)
        rownew = {"n": name, "iv": base64.b64encode(iv).decode(), "k": KEYNAME,
                  "sz": len(ctout), "h": hashlib.sha256(ctout).hexdigest()}
        files = [rownew if x['k'] == KEYNAME else x for x in meta['files']]
        open('/tmp/hpush/meta.json', 'w').write(json.dumps({"v": meta.get('v', 3), "files": files}, separators=(',', ':')))
        print('written %s and meta.json (not pushed)' % name)
    else:
        print('dry run: nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
