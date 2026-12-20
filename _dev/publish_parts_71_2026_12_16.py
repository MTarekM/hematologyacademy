#!/usr/bin/env python3
"""Replace 71 dl: PDF parts with new renders, under their existing dl: keys.

The part name is the sha256 of the CIPHERTEXT, and the IV is random, so the name cannot be
reproduced from the plaintext and cannot be predicted before the write. That is why meta.json is
regenerated from what was actually written in this same run rather than assembled ahead of it, and
why nothing here reuses an old part name.

Guards, each refusing before anything is written:
  * every CSV row's part_now / bytes_now / sha must match the part that is served now
  * every new render must hash to its row's new_plaintext_sha256 and match new_plaintext_bytes
  * a new part name must not already exist on disk - a name collision would overwrite a served part,
    and served parts are the rollback
  * the dl: key must already exist in meta.json; this replaces parts, it never adds a key
  * after the write: each new part decrypts back to the plaintext that produced it

usage: publish_parts_71_2026_12_16.py [--write]
"""
import base64, csv, hashlib, json, os, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

sys.path.insert(0, '/downloads/z299/_dev')
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
CSV = '/downloads/publish-parts-71-2026-12-16-41a471f5.csv'
SRC = '/downloads/held71'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
sha = lambda b: hashlib.sha256(b).hexdigest()
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    write = '--write' in sys.argv
    rows = list(csv.DictReader(open(CSV, encoding='utf-8')))
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    by_key = {}
    for i, e in enumerate(meta['files']):
        by_key.setdefault(e['k'], []).append(i)

    bad = []
    for r in rows:
        idx = by_key.get(r['dl_key'])
        if not idx:
            bad.append((r['record'], 'no meta entry for %s' % r['dl_key'])); continue
        if len(idx) > 1:
            bad.append((r['record'], '%d meta entries for %s' % (len(idx), r['dl_key']))); continue
        e = meta['files'][idx[0]]
        p = os.path.join(ROOT, e['n'])
        if not os.path.exists(p):
            bad.append((r['record'], 'served part %s is not on disk' % e['n'])); continue
        ct = open(p, 'rb').read()
        if sha(ct) != e['h']:
            bad.append((r['record'], 'served part %s does not hash to its meta h' % e['n']))
        if e['n'] != r['part_now']:
            bad.append((r['record'], 'served part is %s, CSV says %s' % (e['n'], r['part_now'])))
        if len(ct) != int(r['bytes_now']) + 16:
            bad.append((r['record'], 'served part %d B is not bytes_now %s + 16' % (len(ct), r['bytes_now'])))
        sp = os.path.join(SRC, r['record'] + '.pdf')
        if not os.path.exists(sp):
            bad.append((r['record'], 'no new render on disk')); continue
        pt = open(sp, 'rb').read()
        if sha(pt) != r['new_plaintext_sha256']:
            bad.append((r['record'], 'new render does not hash to its CSV sha'))
        if len(pt) != int(r['new_plaintext_bytes']):
            bad.append((r['record'], 'new render %d B is not new_plaintext_bytes %s' % (len(pt), r['new_plaintext_bytes'])))
    if bad:
        for rec, why in bad:
            print('REFUSED', rec, why)
        raise SystemExit('STOP: %d row(s) failed a guard; nothing written' % len(bad))
    print('pre-check  %d rows: served part name, size, sha and new render sha/size all agree' % len(rows))

    plan, old_pt, new_pt = [], 0, 0
    for r in rows:
        e = meta['files'][by_key[r['dl_key']][0]]
        pt = open(os.path.join(SRC, r['record'] + '.pdf'), 'rb').read()
        iv = os.urandom(12)
        ct = AESGCM(KEY).encrypt(iv, pt, None)
        name = '%s.bin' % sha(ct)[:16]
        if os.path.exists(os.path.join(ROOT, name)):
            raise SystemExit('STOP: new part name %s already exists - refusing to overwrite a served part' % name)
        old_pt += int(r['bytes_now']); new_pt += len(pt)
        plan.append((r, e, name, iv, ct, pt))

    print('plan       %d parts, plaintext %d -> %d B (delta %+d), ciphertext total %d B'
          % (len(plan), old_pt, new_pt, new_pt - old_pt, sum(len(p[4]) for p in plan)))
    print('names      %d distinct new names, none present on disk' % len({p[2] for p in plan}))
    if not write:
        print('\ndry run: nothing written')
        return 0

    for r, e, name, iv, ct, pt in plan:
        open(os.path.join(ROOT, name), 'wb').write(ct)
        e['n'], e['iv'] = name, base64.b64encode(iv).decode()
        e['sz'], e['h'] = len(ct), sha(ct)

    # meta.json from what was written, read back off the disk
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    back = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    bad = []
    for r, e, name, iv, ct, pt in plan:
        b = [x for x in back['files'] if x['k'] == r['dl_key']][0]
        if b['n'] != name or b['h'] != sha(open(os.path.join(ROOT, name), 'rb').read()):
            bad.append(r['record'])
        got = AESGCM(KEY).decrypt(base64.b64decode(b['iv']), open(os.path.join(ROOT, b['n']), 'rb').read(), None)
        if sha(got) != r['new_plaintext_sha256']:
            bad.append(r['record'] + ' (decrypt)')
    if bad:
        raise SystemExit('STOP: read-back failed for %s' % bad)
    print('written    %d parts; meta.json read back: every entry names its part, its h matches the file, '
          'and every part decrypts to its new plaintext sha' % len(plan))

    nxt = next_build(ROOT)
    bump_label(ROOT, nxt)
    write_version(ROOT, nxt, __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('label      %s' % nxt)
    print('parts      %d new .bin, no served part overwritten, no dl: key changed' % len(plan))
    return 0


if __name__ == '__main__':
    sys.exit(main())
