#!/usr/bin/env python3
"""Which version does the served pack hold: the previous plaintext, or the current one?

For every Step 2 CK id where the served pack and the served plaintext differ, compare the pack row
against the PREVIOUS served plaintext (s2data-66cd424b.js, still served as the rollback). If the pack
matches the previous version on those ids, the pack is one fold stale and students reading the pack
are reading pre-fold items.
"""
import base64, gzip, json, re, subprocess, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
FIELDS = ('stem', 'ask', 'options', 'answer', 'explanation', 'chapter', 'topic', 'source')


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', '/tmp/pk.bin', BASE + name], capture_output=True)
    return open('/tmp/pk.bin', 'rb').read()


def js_rows(b):
    t = b.decode('utf-8')
    return json.loads(t[t.index('['): t.rindex(']') + 1])


def same(a, b, fields=FIELDS):
    return all(json.dumps(a.get(f), sort_keys=True) == json.dumps(b.get(f), sort_keys=True) for f in fields)


def main():
    meta = json.loads(fetch('meta.json'))
    part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    d = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), fetch(part['n']), None)))
    rows = d if isinstance(d, list) else [v for v in d.values() if isinstance(v, list)][0]
    pack = {str(r['id']): r for r in rows if str(r.get('step')) == '2CK'}

    idx = fetch('index.html').decode('utf-8', 'replace')
    cur = {str(r['id']): r for r in js_rows(fetch(re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', idx)[0]))}
    prev = {str(r['id']): r for r in js_rows(fetch('s2data-66cd424b.js'))}
    print('pack 2CK %d | current plaintext %d | previous plaintext %d' % (len(pack), len(cur), len(prev)))

    diffs = [i for i in sorted(set(pack) & set(cur)) if not same(pack[i], cur[i])]
    print('ids where pack differs from current plaintext:', len(diffs))

    match_prev = [i for i in diffs if i in prev and same(pack[i], prev[i])]
    match_cur = [i for i in diffs if same(pack[i], cur[i])]
    other = [i for i in diffs if i not in match_prev and i not in match_cur]
    print('  of those, pack equals the PREVIOUS plaintext:', len(match_prev))
    print('  of those, pack equals the CURRENT plaintext (should be 0):', len(match_cur))
    print('  of those, pack matches neither:', len(other), other[:5])

    # whole-set check: does the pack equal the previous plaintext across all ids?
    common_prev = set(pack) & set(prev)
    same_prev_all = sum(1 for i in common_prev if same(pack[i], prev[i]))
    print('across all %d ids shared with the previous plaintext, pack equals previous on %d' % (len(common_prev), same_prev_all))

    for i in match_prev[:3]:
        a, b, c = pack[i], prev[i], cur[i]
        for f in FIELDS:
            if json.dumps(a.get(f), sort_keys=True) != json.dumps(c.get(f), sort_keys=True):
                print('   %s.%s  pack=%r  current=%r  previous=%r' % (i, f, str(a.get(f))[:70], str(c.get(f))[:70], str(b.get(f))[:70]))
                break
    return 0


if __name__ == '__main__':
    sys.exit(main())
