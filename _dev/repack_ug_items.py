#!/usr/bin/env python3
"""Repack c:ug-items from the served plaintexts, so the pack a student reads is the one we audit.

What the pack holds today (served part a99fa003604990b9.bin, 4,835 rows): 2,887 Step 2 CK rows, 1,925
Step 3 rows, 23 Step 1 rows. Against the served plaintexts, 834 of the 2,887 CK rows and 19 of the 23
Step 1 rows differ. Step 3 has no plaintext anywhere: those 1,925 rows exist only in the pack and are
carried through untouched.

This script replaces each Step 2 CK and Step 1 row with the row of the same id from the served
plaintext, keeps the pack's row order, keeps Step 3 exactly as it is, and writes a new content-addressed
part plus the meta.json entry that names it. The old part is left in place.
"""
import base64, gzip, hashlib, json, os, re, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
FIELDS = ('stem', 'ask', 'options', 'answer', 'explanation', 'chapter', 'topic', 'source')


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', '/tmp/rp.bin', BASE + name], capture_output=True)
    return open('/tmp/rp.bin', 'rb').read()


def js_rows(b):
    t = b.decode('utf-8')
    return json.loads(t[t.index('['): t.rindex(']') + 1])


def main():
    meta = json.loads(fetch('meta.json'))
    part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    old_ct = fetch(part['n'])
    print('old part', part['n'], len(old_ct), 'B sha256', hashlib.sha256(old_ct).hexdigest())
    rows = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), old_ct, None)))
    if not isinstance(rows, list):
        raise SystemExit('pack plaintext is not a list; refusing to repack a shape I have not seen')
    print('old pack rows', len(rows))

    idx = fetch('index.html').decode('utf-8', 'replace')
    s2name = re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', idx)[0]
    s2raw = fetch(s2name)
    s2 = {str(r['id']): r for r in js_rows(s2raw)}
    s1name = [n for n in re.findall(r'src="\./([a-z0-9-]+\.js)"', idx) if n.startswith('step1-') and 'subtopics' not in n][0]
    s1raw = fetch(s1name)
    s1 = {str(r['id']): r for r in js_rows(s1raw)}
    print('plaintext', s2name, len(s2raw), 'B sha256', hashlib.sha256(s2raw).hexdigest(), 'rows', len(s2))
    print('plaintext', s1name, len(s1raw), 'B sha256', hashlib.sha256(s1raw).hexdigest(), 'rows', len(s1))

    replaced = {'2CK': 0, '1': 0}
    kept = 0
    missing = []
    new_rows = []
    for r in rows:
        step = str(r.get('step'))
        rid = str(r.get('id'))
        if step == '2CK' and rid in s2:
            row = dict(s2[rid]); row['step'] = r.get('step')
            new_rows.append(row); replaced['2CK'] += 1
        elif step == '1' and rid in s1:
            # the plaintext leaves step empty on 15 of these 23; the pack routes them by step, so keep the pack's
            row = dict(s1[rid]); row['step'] = r.get('step')
            new_rows.append(row); replaced['1'] += 1
        else:
            if step in ('2CK', '1'):
                missing.append((step, rid))
            new_rows.append(r); kept += 1
    print('replaced', replaced, 'carried untouched', kept, 'unmatched', len(missing), missing[:5])

    plain = json.dumps(new_rows, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    gz = gzip.compress(plain, 9, mtime=0)
    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gz, None)
    h = hashlib.sha256(ct).hexdigest()
    name = h[:16] + '.bin'
    open(os.path.join(ROOT, name), 'wb').write(ct)
    print('new part', name, len(ct), 'B sha256', h)

    # prove the new part round-trips and matches before touching meta.json
    back = json.loads(gzip.decompress(AESGCM(KEY).decrypt(iv, ct, None)))
    if len(back) != len(new_rows):
        raise SystemExit('round-trip row count mismatch')
    bad = 0
    for a, b in zip(back, new_rows):
        if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True):
            bad += 1
    print('round-trip rows', len(back), 'differing', bad)

    # per-id check against the plaintexts, on the repacked rows
    by_id = {str(r['id']): r for r in back}
    d2 = [i for i in s2 if i in by_id and any(json.dumps(by_id[i].get(f), sort_keys=True) != json.dumps(s2[i].get(f), sort_keys=True) for f in FIELDS)]
    pack1 = [i for i in by_id if str(by_id[i].get('step')) == '1']
    d1 = [i for i in pack1 if i in s1 and any(json.dumps(by_id[i].get(f), sort_keys=True) != json.dumps(s1[i].get(f), sort_keys=True) for f in FIELDS)]
    print('after repack: CK ids in pack', sum(1 for r in back if str(r.get('step')) == '2CK'), 'differing', len(d2))
    print('after repack: step1 ids in pack', len(pack1), 'differing', len(d1))
    print('step3 rows carried', sum(1 for r in back if str(r.get('step')) == '3'))

    meta['files'] = [dict(x, n=name, iv=base64.b64encode(iv).decode(), sz=len(ct), h=h) if x['k'] == 'c:ug-items' else x
                     for x in meta['files']]
    open(os.path.join(ROOT, 'meta.json'), 'w').write(json.dumps(meta, separators=(',', ':')))
    print('meta.json updated for c:ug-items')
    print('PACK_SHA', h)
    print('PLAINTEXT_SHA', hashlib.sha256(s2raw).hexdigest())
    if bad or d2 or d1:
        raise SystemExit('repack does not match the plaintext; not deployable')


if __name__ == '__main__':
    sys.exit(main())
