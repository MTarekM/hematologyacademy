#!/usr/bin/env python3
"""Compare the served Step 2 CK rows in the encrypted pack against the served s2data plaintext.

This is not the toolchain lane's assertion; it is my own measurement of the same question, run while
that script is missing: are the 2CK rows a student reads from the pack the same rows the gate audits
in the plaintext, by id and by field.

Field set compared per row: stem, ask, options, answer, explanation, chapter, topic, source.
"""
import base64, gzip, hashlib, json, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
FIELDS = ('stem', 'ask', 'options', 'answer', 'explanation', 'chapter', 'topic', 'source')


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', '/tmp/pk.bin', BASE + name], capture_output=True)
    return open('/tmp/pk.bin', 'rb').read()


def main():
    meta = json.loads(fetch('meta.json'))
    part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    raw = fetch(part['n'])
    print('pack part', part['n'], len(raw), 'B sha256', hashlib.sha256(raw).hexdigest())
    plain = AESGCM(KEY).decrypt(base64.b64decode(part['iv']), raw, None)
    d = json.loads(gzip.decompress(plain))
    rows = d if isinstance(d, list) else [v for v in d.values() if isinstance(v, list)][0]
    pack = {str(r['id']): r for r in rows if str(r.get('step')) == '2CK'}
    print('pack 2CK rows', len(pack), 'distinct ids', len(pack))

    idx = fetch('index.html').decode('utf-8', 'replace')
    import re
    s2name = re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', idx)[0]
    s2raw = fetch(s2name)
    t = s2raw.decode('utf-8')
    s2 = json.loads(t[t.index('['): t.rindex(']') + 1])
    plain_rows = {str(r['id']): r for r in s2}
    print('s2data', s2name, len(s2raw), 'B sha256', hashlib.sha256(s2raw).hexdigest(), 'rows', len(plain_rows))

    only_pack = sorted(set(pack) - set(plain_rows))
    only_plain = sorted(set(plain_rows) - set(pack))
    print('ids only in pack', len(only_pack), only_pack[:5])
    print('ids only in plaintext', len(only_plain), only_plain[:5])

    diffs = []
    for i in sorted(set(pack) & set(plain_rows)):
        a, b = pack[i], plain_rows[i]
        bad = [f for f in FIELDS if json.dumps(a.get(f), sort_keys=True) != json.dumps(b.get(f), sort_keys=True)]
        if bad:
            diffs.append((i, bad))
    print('ids present in both', len(set(pack) & set(plain_rows)))
    print('ids that differ in at least one field', len(diffs))
    for i, bad in diffs[:8]:
        print('   ', i, bad)
    print()
    print('VERDICT', 'pack and plaintext agree on every 2CK row' if not (only_pack or only_plain or diffs)
          else 'DIVERGED')
    return 0 if not (only_pack or only_plain or diffs) else 1


if __name__ == '__main__':
    sys.exit(main())
