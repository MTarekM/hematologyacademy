#!/usr/bin/env python3
"""Fold verified MRCP delivery payloads from BOTH lanes into the served c:mrcp-items pack.

Inputs are the two delivery manifests (pharmacology coverage manifest, gastro block manifest) and the
payload files on disk. Every payload is verified against its manifest row before a single row is taken
from it: sha256 prefix, byte count, and row count. A payload that does not match is refused outright.

Row selection, which is the whole point of this script:
  - only ids the served pack does not already carry are candidates, so a partial block cannot be
    folded twice and a re-run is safe;
  - the replacement payload is authoritative for its own ids: every other payload skips an id the
    replacement carries, so a superseded permuted copy cannot land beside it;
  - candidates are ordered by numeric id, then by prefix, so both lanes interleave in one sequence;
  - at most --max-rows are folded in one run, which is one publish and one verdict.

Guards, all fail-closed: the part on disk must hash to meta.json's record; every payload field must
already exist in the pack's own field union; every pre-existing row must re-serialise byte-identically;
the new part must decrypt to exactly the list that was built before anything is written.

usage: fold_mrcp_sweep_2026-12-17.py [--max-rows 240] [--write]
"""
import argparse, base64, csv, datetime, glob, gzip, hashlib, json, os, re, subprocess, sys

sys.path.insert(0, '/downloads/z299/_dev')
from version_write import next_build, write_version
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
PHARM_MAN = D + '/SERVED-COVERAGE-BY-BLOCK-2026-12-17-b5f5e868.csv'
MRC2_MAN = D + '/pharm-block-manifest-be79e59e.csv'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def rows_of(path):
    d = json.loads(open(path, 'rb').read().decode('utf-8'))
    if isinstance(d, list):
        return d
    for k in ('items', 'rows'):
        if isinstance(d.get(k), list):
            return d[k]
    raise SystemExit('STOP: %s carries no row list' % path)


def payload_candidates(name_or_block, kind):
    """Every file on disk that could be the payload for this manifest row, best first.

    A block can have several copies on disk: a stale revision and the manifest-matching one. The
    caller picks by sha256 against the manifest, never by name order, because a name is not evidence
    of the bytes behind it.
    """
    if kind == 'pharm':
        hits = [f for f in os.listdir(D) if re.match(r'^pharm-%s-fold-delivery.*\.json$' % re.escape(name_or_block), f)]
        hits.sort(key=lambda f: ('(1)' in f, f))
    else:
        base = name_or_block.rsplit('.js', 1)[0]
        hits = sorted((f for f in os.listdir(D) if f.startswith(base) and f.endswith('.json')), key=len)
    return [os.path.join(D, f) for f in hits]


def pick_payload(cands, sha8):
    """The candidate whose sha256 prefix is the manifest's, or None."""
    for c in cands:
        if hashlib.sha256(open(c, 'rb').read()).hexdigest()[:8] == sha8:
            return c
    return None


def collect():
    """Return (verified payload list, refusals). Each payload: dict(label, path, sha, rows, replacement)."""
    out, refused, missing = [], [], []
    for x in csv.DictReader(open(PHARM_MAN, encoding='utf-8-sig')):
        if x['verdict'] != 'NOT SERVED':
            continue
        cands = payload_candidates(x['block'], 'pharm')
        if not cands:
            missing.append(x['block'])
            continue
        out.append(dict(label=x['block'], kind='pharm', path=cands,
                        sha8=x['payload_sha8'], bytes=int(x['payload_bytes']), n=int(x['rows_written']),
                        replacement=False))
    for x in csv.DictReader(open(MRC2_MAN, encoding='utf-8-sig')):
        cands = payload_candidates(x['payload'], 'mrc2')
        if not cands:
            missing.append(x['id_range'])
            continue
        out.append(dict(label=x['id_range'], kind='mrc2', path=cands,
                        sha8=x['sha8'], bytes=int(x['bytes']), n=int(x['rows']),
                        replacement=x['id_range'] == '421-456 replacement'))
    verified = []
    for p in out:
        chosen = pick_payload(p['path'], p['sha8'])
        if chosen is None:
            raw = open(p['path'][0], 'rb').read()
            refused.append((p['label'], 'no copy on disk matches the manifest sha8 %s (best has %s)'
                            % (p['sha8'], hashlib.sha256(raw).hexdigest()[:8])))
            continue
        p['path'] = chosen
        raw = open(p['path'], 'rb').read()
        sha = hashlib.sha256(raw).hexdigest()
        if sha[:8] != p['sha8']:
            refused.append((p['label'], 'sha256 %s is not the manifest sha8 %s' % (sha[:8], p['sha8'])))
            continue
        if len(raw) != p['bytes']:
            refused.append((p['label'], '%d B is not the manifest %d B' % (len(raw), p['bytes'])))
            continue
        rows = rows_of(p['path'])
        if len(rows) != p['n']:
            refused.append((p['label'], '%d rows is not the manifest %d' % (len(rows), p['n'])))
            continue
        p['rows'] = rows
        verified.append(p)
    return verified, refused, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-rows', type=int, default=240)
    ap.add_argument('--only', default=None, help='comma-separated payload labels to take rows from')
    ap.add_argument('--exclude-ledger', default=None,
                    help='withdraw ledger whose ids must never be folded again')
    ap.add_argument('--extra', action='append', default=[],
                    help="payload not named by a manifest, as 'path|sha8|label' (repeatable)")
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    # THE WITHDRAWAL CHECK COMES FIRST - see _dev/withdrawn_guard.py. Runs over every payload file named on
    # the command line and every --extra before any of them is parsed for rows or for a gate verdict.
    import withdrawn_guard
    for _p in [x for x in getattr(a, 'payloads', []) or []] + list(a.extra or []):
        withdrawn_guard.refuse_if_withdrawn(_p)

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:mrcp-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    h = hashlib.sha256(blob).hexdigest()
    if not h.startswith(row['h'][:len(row['h'])]):
        raise SystemExit('STOP: the part on disk does not hash to the meta row')
    items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
    before = json.loads(json.dumps(items))
    by = {x['id']: x for x in items}
    fields = set()
    for x in items:
        fields |= set(x.keys())
    print('store      c:mrcp-items %s, %d items' % (row['n'], len(items)))
    print('served     MRCP1-PHARM %d | MRCP2-PHARM %d | pack %d'
          % (sum(1 for i in by if i.startswith('MRCP1-PHARM-')),
             sum(1 for i in by if i.startswith('MRCP2-PHARM-')), len(items)))

    verified, refused, missing = collect()
    for spec in a.extra:
        path, sha8, label = spec.split('|', 2)
        raw = open(path, 'rb').read()
        got = hashlib.sha256(raw).hexdigest()
        if got[:8] != sha8:
            raise SystemExit('STOP: extra payload %s sha256 %s is not the declared %s' % (label, got[:8], sha8))
        rows = rows_of(path)
        verified.append(dict(label=label, kind='extra', path=path, sha8=sha8, bytes=len(raw),
                             n=len(rows), replacement=False, rows=rows))
        print('extra      %-24s %3d rows, sha256 %s verified against the declared sha8' % (label, len(rows), got[:8]))
    print('not on disk: %d payload(s) the manifests name and this lane does not hold: %s'
          % (len(missing), ', '.join(missing[:20]) + (' ...' if len(missing) > 20 else '')))
    print('payloads   %d verified of %d offered, %d refused' % (len(verified), len(verified) + len(refused), len(refused)))
    for lbl, why in refused:
        print('  REFUSED %-24s %s' % (lbl, why))

    withdrawn = set()
    if a.exclude_ledger:
        for line in open(a.exclude_ledger, encoding='utf-8').read().splitlines()[1:]:
            if line.strip():
                withdrawn.add(line.split('\t')[0].strip())
        print('exclusion  %d withdrawn ids will not be folded again' % len(withdrawn))
    if a.only:
        keep = {x.strip() for x in a.only.split(',') if x.strip()}
        before_n = len(verified)
        verified = [p for p in verified if p['label'] in keep]
        print('only       %d of %d payloads selected: %s' % (len(verified), before_n, sorted(keep)))

    rep_ids = set()
    for p in verified:
        if p['replacement']:
            rep_ids |= {str(r['id']) for r in p['rows']}
    print('replacement ids held authoritative: %d' % len(rep_ids))

    cand = {}
    for p in verified:
        for r in p['rows']:
            i = str(r['id'])
            if i in by:
                continue
            if i in withdrawn:
                continue          # a withdrawn id stays withdrawn; a fold must not resurrect it
            if i in rep_ids and not p['replacement']:
                continue          # a superseded permuted copy never lands beside the replacement
            extra = set(r.keys()) - fields
            if extra:
                raise SystemExit('STOP: %s row %s carries fields the pack never had: %s' % (p['label'], i, sorted(extra)))
            cand[i] = (r, p['label'])
    def key(i):
        pre, num = i.rsplit('-', 1)
        return (int(num), pre)
    ordered = sorted(cand, key=key)
    take = ordered[:a.max_rows]
    print('candidates %d absent ids across both lanes; folding %d (cap %d), %s .. %s'
          % (len(ordered), len(take), a.max_rows, take[0] if take else '-', take[-1] if take else '-'))
    per = {}
    for i in take:
        per[cand[i][1]] = per.get(cand[i][1], 0) + 1
    for lbl in sorted(per):
        print('  %-24s %3d rows' % (lbl, per[lbl]))

    added = [cand[i][0] for i in take]
    items.extend(added)
    for r in added:
        by[r['id']] = r
    # Containment by ID, plus an explicit length check. zip() alone stops at the shorter list, so a
    # truncation would pass a zip-based comparison in silence; the length check is what makes the
    # "untouched" claim cover removals as well as edits.
    if len(items) != len(before) + len(added):
        raise SystemExit('STOP: row count %d is not %d + %d' % (len(items), len(before), len(added)))
    after_by = {x['id']: x for x in items}
    missing = [o['id'] for o in before if o['id'] not in after_by]
    if missing:
        raise SystemExit('STOP: pre-existing records disappeared: %r' % missing[:5])
    bad = [o['id'] for o in before if enc(o) != enc(after_by[o['id']])]
    if bad:
        raise SystemExit('STOP: a pre-existing record changed: %r' % bad[:5])
    print('containment: %d of %d pre-existing records present and byte-identical, %d appended, row count checked'
          % (len(before), len(before), len(added)))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h2 = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h2[:16]
    back = json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv, ct, None)))
    if enc(back) != enc(items):
        raise SystemExit('STOP: the new part does not decrypt to the list that was built')
    print('blob       %s -> %s (%d -> %d B), %d -> %d rows' % (row['n'], name, len(blob), len(ct), len(items) - len(added), len(items)))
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
    # The registry is a projection of the payload, so it is generated from the chunk in this worktree
    # rather than hand-built: a registry that lags its own payload shows two Step 1 totals on the site.
    # The served records are no longer stamped from the worktree: one tool measures the origin and writes
    # all four with one stamp (served_records_2026-12-17.py). Run it once this build serves, or the stamp
    # will name the build the origin was serving when it ran.
    for script, args in (('served_records_2026-12-17.py', ['--write']),):
        r = subprocess.run([sys.executable, os.path.join(ROOT, '_dev', script)] + args,
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit('STOP: %s failed: %s' % (script, r.stderr or r.stdout))
        print('records    %s ok' % script)
    print('written    %s, meta.json (v4, measured_build %s, measured_at %s), version.json, build.json, index.html, sw.js'
          % (name, nxt, ts))
    return 0


if __name__ == '__main__':
    sys.exit(main())
