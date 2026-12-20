#!/usr/bin/env python3
"""Withdraw an explicit list of ids from the served c:mrcp-items pack, with a verification path.

This is the multi-id replacement for _dev/withdraw_rheum187_2026-12-12.py, which can drop one hard-coded
id and proves less. Nothing here runs until a ledger has been checked: the tool takes the ledger as its
input and refuses to guess.

Input is a ledger file, JSON or TSV, one row per removal:
    {"drop": "MRCP2-PHARM-451", "keep": "MRCP2-PHARM-450", "reason": "duplicate of the kept sibling"}

Guards, every one fail-closed and printed:
  - the part on disk must hash to the sha256 meta.json records for it;
  - every id named for removal must be served; a ledger that names an id which is not served is refused
    outright rather than silently skipped, because a ledger and a pack that disagree mean one of them is
    wrong and this tool is not the place to decide which;
  - every surviving id named beside a removal must itself be served, and must not be one of the removals;
  - no id may be named twice;
  - the row count must drop by exactly the number of ids removed;
  - every remaining record must re-serialise byte-identically, compared by id, with an explicit length
    check so a truncation cannot pass in silence;
  - the inverse patch must reproduce the served plaintext exactly: putting every removed row back in its
    original position must rebuild the bytes the origin serves today;
  - the new part must decrypt and gunzip to exactly the list that was built, before anything is written;
  - the new part is named from its own ciphertext sha256 and the previous part stays served as rollback.

The publish verdict prints, for every removal, the id dropped and the surviving id beside it, so the
report can be checked against the ledger line by line.

usage: withdraw_mrcp_ids_2026-12-17.py --ledger PATH [--write]
"""
import argparse, base64, datetime, gzip, hashlib, json, os, subprocess, sys

sys.path.insert(0, '/downloads/z299/_dev')
from version_write import next_build, write_version
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def read_ledger(path):
    text = open(path, encoding='utf-8').read()
    if path.endswith('.json'):
        rows = json.loads(text)
        if isinstance(rows, dict):
            rows = rows.get('rows') or rows.get('removals') or []
    else:
        lines = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith('#')]
        head = [h.strip().lower() for h in lines[0].split('\t')]
        rows = [dict(zip(head, [c.strip() for c in l.split('\t')])) for l in lines[1:]]
    out = []
    refused_sections = []
    for r in rows:
        drop = (r.get('drop') or r.get('id') or '').strip()
        keep = (r.get('keep') or r.get('survivor') or '').strip() or None
        if not drop:
            raise SystemExit('STOP: a ledger row names no id to drop: %r' % (r,))
        # A ledger may carry a section column, and a section that is not SAME-PART is not a removal:
        # the duplicate ledger of 2026-12-17 carries 18 CROSS-PART rows that are the same fact taught in
        # both banks, every id of them served and valid, so a tool that read the ids and ignored the
        # column would delete eighteen live rows without refusing anything. The column a person must
        # read is a column the tool reads too.
        section = (r.get('section') or '').strip().upper()
        if section and section != 'SAME-PART':
            refused_sections.append((drop, section))
            continue
        out.append({'drop': drop, 'keep': keep, 'reason': (r.get('reason') or '').strip()})
    if refused_sections:
        print('refused    %d ledger row(s) whose section is not SAME-PART: %s'
              % (len(refused_sections), ', '.join('%s (%s)' % (d, s) for d, s in refused_sections[:6])))
    if not out:
        raise SystemExit('STOP: the ledger names no removals')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    plan = read_ledger(a.ledger)
    drops = [p['drop'] for p in plan]
    if len(set(drops)) != len(drops):
        dup = sorted({d for d in drops if drops.count(d) > 1})
        raise SystemExit('STOP: the ledger names these ids twice: %r' % dup)

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:mrcp-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the part on disk does not hash to the meta row')
    items = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None)))
    before = json.loads(json.dumps(items))
    order = [x['id'] for x in items]
    by = {x['id']: x for x in items}
    print('store      c:mrcp-items %s, %d items' % (row['n'], len(items)))

    not_served = [d for d in drops if d not in by]
    if not_served:
        raise SystemExit('STOP: the ledger names ids that are not served: %r' % not_served)
    for p in plan:
        if p['keep']:
            if p['keep'] not in by:
                raise SystemExit('STOP: %s names survivor %s, which is not served' % (p['drop'], p['keep']))
            if p['keep'] in by and p['keep'] in drops:
                raise SystemExit('STOP: %s names survivor %s, which the ledger also removes' % (p['drop'], p['keep']))
    print('ledger     %d removals, every id served, every named survivor served' % len(plan))

    removed = [by[d] for d in drops]
    keep_ids = {d: by[d] for d in drops}
    items = [x for x in items if x['id'] not in set(drops)]
    if len(items) != len(before) - len(drops):
        raise SystemExit('STOP: %d rows remain, expected %d' % (len(items), len(before) - len(drops)))
    after_by = {x['id']: x for x in items}
    missing = [i for i in order if i not in drops and i not in after_by]
    if missing:
        raise SystemExit('STOP: these records disappeared without being named: %r' % missing[:5])
    bad = [i for i in order if i not in drops and enc(after_by[i]) != enc(by[i])]
    if bad:
        raise SystemExit('STOP: a surviving record changed: %r' % bad[:5])
    print('containment: %d of %d surviving records byte-identical by id, %d -> %d rows'
          % (len(items), len(before) - len(drops), len(before), len(items)))

    # inverse patch: put every removed row back where it was and the served plaintext must rebuild exactly
    restored = list(items)
    for i in sorted((order.index(d) for d in drops), reverse=False):
        restored.insert(i, by[order[i]])
    if enc(restored) != enc(before):
        raise SystemExit('STOP: the inverse patch does not reproduce the served plaintext')
    print('inverse    putting all %d rows back reproduces the served plaintext byte for byte' % len(drops))

    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(enc(items).encode(), mtime=0), None)
    h2 = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h2[:16]
    back = json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv, ct, None)))
    if enc(back) != enc(items):
        raise SystemExit('STOP: the new part does not decrypt to the list that was built')
    print('blob       %s -> %s (%d -> %d B)' % (row['n'], name, len(blob), len(ct)))
    print('removals, dropped -> surviving:')
    for p in plan:
        print('  %-22s -> %s' % (p['drop'], p['keep'] or '(no survivor named)'))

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
    print('STAGE next the meta guard: python3 _dev/verify_meta_parts.py --meta <served meta.json> after the build')
    return 0


if __name__ == '__main__':
    sys.exit(main())
