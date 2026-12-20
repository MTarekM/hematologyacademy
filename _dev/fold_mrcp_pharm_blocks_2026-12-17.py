#!/usr/bin/env python3
"""Fold verified MRCP pharmacology delivery blocks into the served c:mrcp-items pack.

The pack part IS the store: there is no source chunk behind it. This reads the part the worktree
meta.json names, verifies it hashes to that record, decrypts it, appends the rows of each payload
that are genuinely absent from the served set, re-encrypts, writes a NEW part named from its own
ciphertext sha256, repoints meta.json at it and leaves the old part on disk as the rollback.

Guards, all fail-closed and all printed:
  - the part on disk must hash to the sha256 meta.json records for it;
  - every payload's sha256 prefix must equal the coverage manifest's payload_sha8 (a payload whose
    bytes are not the delivered bytes is not folded);
  - a payload's row count must equal the manifest's rows_written;
  - every payload id must fall inside its block's first_id..last_id range;
  - an id already served is skipped and counted, never overwritten and never folded twice;
  - every field a payload row carries must already exist in the served pack's own field union, so a
    payload cannot introduce a field the bank never carried;
  - every pre-existing row must re-serialise byte-identically, so the fold cannot touch a served row;
  - the new part must decrypt and gunzip to exactly the expected row list before anything is written.

usage: fold_mrcp_pharm_blocks_2026-12-17.py --blocks Z,AA,AB [--write]
"""
import argparse, base64, csv, datetime, gzip, hashlib, json, os, re, subprocess, sys

sys.path.insert(0, '/downloads/z299/_dev')
from version_write import next_build, write_version
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
MANIFEST = D + '/SERVED-COVERAGE-BY-BLOCK-2026-12-17-b5f5e868.csv'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def payload_path(block):
    hits = sorted(f for f in os.listdir(D)
                  if re.match(r'^pharm-%s-fold-delivery.*\.json$' % re.escape(block), f))
    if not hits:
        raise SystemExit('STOP: no payload file on disk for block %s' % block)
    # a file downloaded twice lands as "... (1).json"; the first name is the canonical one
    hits.sort(key=lambda f: ('(1)' in f, f))
    return os.path.join(D, hits[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--blocks', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()]

    man = {x['block']: x for x in csv.DictReader(open(MANIFEST, encoding='utf-8-sig'))}
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:mrcp-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    h = hashlib.sha256(blob).hexdigest()
    if not h.startswith(row['h'][:len(row['h'])]):
        raise SystemExit('STOP: the part on disk does not hash to the meta row (%s vs %s)' % (h[:16], row['h'][:16]))
    items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
    before = json.loads(json.dumps(items))
    by = {x['id']: x for x in items}
    fields = set()
    for x in items:
        fields |= set(x.keys())
    print('store      c:mrcp-items %s, %d items, %d fields' % (row['n'], len(items), len(fields)))
    print('served     MRCP1-PHARM %d | MRCP2-PHARM %d | pack %d'
          % (sum(1 for i in by if i.startswith('MRCP1-PHARM-')),
             sum(1 for i in by if i.startswith('MRCP2-PHARM-')), len(items)))

    added, skipped, dropped = [], [], []
    for b in blocks:
        m = man[b]
        p = payload_path(b)
        raw = open(p, 'rb').read()
        sha = hashlib.sha256(raw).hexdigest()
        if sha[:8] != m['payload_sha8']:
            raise SystemExit('STOP: block %s payload sha256 %s is not the manifest sha8 %s' % (b, sha[:8], m['payload_sha8']))
        if len(raw) != int(m['payload_bytes']):
            raise SystemExit('STOP: block %s is %d B, manifest says %s B' % (b, len(raw), m['payload_bytes']))
        rows = json.loads(raw.decode('utf-8'))
        if len(rows) != int(m['rows_written']):
            raise SystemExit('STOP: block %s carries %d rows, manifest says %s' % (b, len(rows), m['rows_written']))
        lo = int(m['first_id'].rsplit('-', 1)[1]); hi = int(m['last_id'].rsplit('-', 1)[1])
        b_add, b_skip = 0, 0
        for r in rows:
            n = int(str(r['id']).rsplit('-', 1)[1])
            if not (lo <= n <= hi):
                raise SystemExit('STOP: block %s carries %s outside %s..%s' % (b, r['id'], m['first_id'], m['last_id']))
            extra = set(r.keys()) - fields
            if extra:
                raise SystemExit('STOP: block %s row %s carries fields the pack never had: %s' % (b, r['id'], sorted(extra)))
            if r['id'] in by:
                skipped.append(r['id']); b_skip += 1; continue
            items.append(r); by[r['id']] = r; added.append(r['id']); b_add += 1
        print('  %-3s %-22s payload %3d rows | absent %3d | already served %d'
              % (b, m['first_id'][-7:] + '..' + m['last_id'][-7:], len(rows), b_add, b_skip))

    bad = [o['id'] for o, n in zip(before, items) if enc(o) != enc(n)]
    if bad:
        raise SystemExit('STOP: a pre-existing record changed: %r' % bad[:5])
    print('containment: %d of %d pre-existing records untouched, %d appended, %d skipped as already served'
          % (len(before), len(before), len(added), len(skipped)))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h2 = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h2[:16]
    # the new part must decrypt to exactly the list we built, before anything is written
    back = json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv, ct, None)))
    if enc(back) != enc(items):
        raise SystemExit('STOP: the new part does not decrypt to the list that was built')
    print('blob       %s -> %s (%d -> %d B), %d -> %d rows'
          % (row['n'], name, len(blob), len(ct), len(items) - len(added), len(items)))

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
    print('written    %s, meta.json (v4, measured_build %s, measured_at %s), version.json, build.json, index.html, sw.js'
          % (name, nxt, ts))
    print('folded     %d rows: %s .. %s' % (len(added), added[0], added[-1]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
