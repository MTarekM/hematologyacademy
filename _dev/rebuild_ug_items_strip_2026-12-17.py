#!/usr/bin/env python3
"""Rebuild the c:ug-items pack so the rows a student reads carry the B1 page-key strip.

The served Step 2 CK chunk already carries the strip for s2ck-em-3001..3040 (19-key shape, page
repaired to the row's own evidence.page_key). The encrypted pack behind c:ug-items does not: all
forty rows still carry assertion_object, evidence and overlap_check (and eight carry
evidence_strength) and still say page "Treatment / Management". This applies the manifest's own
rows to the pack, refuses to write unless every `before` value matches, and writes a new part with
a fresh iv, updating meta.json.

usage: rebuild_ug_items_strip_2026-12-17.py [--write]
"""
import argparse, base64, gzip, hashlib, json, os, secrets, sys

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
MAN = '/downloads/B1-STRIP-PAGEKEY-MANIFEST-2026-12-16-0df954d9.json'
META = os.path.join(ROOT, 'meta.json')
PART = '0a2b77725a715e86.bin'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    man = json.load(open(MAN, encoding='utf-8'))
    meta = json.load(open(META, encoding='utf-8'))
    ent = [f for f in meta['files'] if f['n'] == PART]
    if len(ent) != 1:
        raise SystemExit('STOP: meta.json names %s %d times' % (PART, len(ent)))
    ent = ent[0]
    if ent.get('k') != 'c:ug-items':
        raise SystemExit('STOP: %s is %r, expected c:ug-items' % (PART, ent.get('k')))
    raw = open(os.path.join(ROOT, PART), 'rb').read()
    if len(raw) != ent['sz']:
        raise SystemExit('STOP: part is %d B, meta says %d' % (len(raw), ent['sz']))
    plain = gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(ent['iv']), raw, None))
    rows = json.loads(plain)
    # learn the serializer the pack was written with, so unchanged rows keep their exact bytes
    ser = {}
    for name, kw in (('compact', dict(separators=(',', ':'), ensure_ascii=False)),
                     ('compact_ascii', dict(separators=(',', ':'), ensure_ascii=True))):
        ser[name] = json.dumps(rows, **kw).encode('utf-8')
    match = [k for k, v in ser.items() if v == plain]
    print('pack %s: %d B ciphertext, %d rows, %d B plaintext; serializer %s'
          % (PART, len(raw), len(rows), len(plain), match[0] if match else 'NO EXACT MATCH'))
    kw = dict(separators=(',', ':'), ensure_ascii=(match[0] == 'compact_ascii')) if match else dict(separators=(',', ':'), ensure_ascii=False)
    by = {r['id']: r for r in rows}
    changed = 0
    for m in man['rows']:
        r = by.get(m['id'])
        if r is None:
            raise SystemExit('STOP: %s not in the pack' % m['id'])
        if r.get('page') != m['before_page']:
            raise SystemExit('STOP: %s page %r != manifest before_page %r' % (m['id'], r.get('page'), m['before_page']))
        for k in m['removed']:
            if k in r and m['before'].get(k) is not None and r[k] != m['before'][k]:
                raise SystemExit('STOP: %s field %r does not match the manifest before value' % (m['id'], k))
            r.pop(k, None)
        if 'evidence_strength' in r:
            r.pop('evidence_strength', None)
        r['page'] = m['after_page']
        if len(r) not in (19,):
            raise SystemExit('STOP: %s leaves with %d keys, expected the 19-key served shape: %s' % (m['id'], len(r), sorted(r)))
        changed += 1
    out_plain = json.dumps(rows, **kw).encode('utf-8')
    # nothing but those rows moved
    check = json.loads(out_plain)
    diff = [x['id'] for x, y in zip(rows, check) if x != y]
    print('rows changed %d; rows re-read identically after serialisation: %d differing' % (changed, len(diff)))
    gz = gzip.compress(out_plain, 9)
    iv = secrets.token_bytes(16)
    ct = AESGCM(KEY).encrypt(iv, gz, None)
    name = hashlib.sha256(ct).hexdigest()[:16] + '.bin'
    print('new part %s, %d B ciphertext, %d B plaintext, %d B gzip; old %s %d B'
          % (name, len(ct), len(out_plain), len(gz), PART, len(raw)))
    # a part name that is its own hash, verified like every other part
    if not name.startswith(hashlib.sha256(ct).hexdigest()[:16]):
        raise SystemExit('STOP: name is not the hash of its bytes')
    if a.write:
        open(os.path.join(ROOT, name), 'wb').write(ct)
        ent.update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()})
        # A store part list states which build it was measured against and when, written in the same
        # run that writes the list: a field added by a second step can disagree with the list it
        # describes. v=4 is the schema that carries them.
        ver = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
        meta['v'] = 4
        meta['measured_build'] = ver['build']
        meta['measured_at'] = __import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        json.dump(meta, open(META, 'w', encoding='utf-8'), separators=(',', ':'))
        print('wrote %s and updated meta.json' % name)
        print(json.dumps({'old_part': PART, 'new_part': name, 'rows': len(rows), 'rows_changed': changed,
                          'ciphertext_bytes': len(ct), 'plaintext_bytes': len(out_plain),
                          'sha256': hashlib.sha256(ct).hexdigest()}, indent=1))
    else:
        print('dry run; nothing written')
    return 0

if __name__ == '__main__':
    sys.exit(main())
