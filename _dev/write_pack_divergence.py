import base64, collections, gzip, json, re, subprocess, datetime, hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
F = ('stem', 'ask', 'options', 'answer', 'explanation', 'chapter', 'topic', 'source')


def fetch(n):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '100', '-o', '/tmp/pk.bin', BASE + n], capture_output=True)
    return open('/tmp/pk.bin', 'rb').read()


def js(b):
    t = b.decode('utf-8')
    return json.loads(t[t.index('['):t.rindex(']') + 1])


meta = json.loads(fetch('meta.json'))
part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
raw = fetch(part['n'])
d = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), raw, None)))
rows = d if isinstance(d, list) else [v for v in d.values() if isinstance(v, list)][0]
pack = {str(r['id']): r for r in rows if str(r.get('step')) == '2CK'}
idx = fetch('index.html').decode('utf-8', 'replace')
cur_name = re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', idx)[0]
cur_raw = fetch(cur_name)
cur = {str(r['id']): r for r in js(cur_raw)}
prev = {str(r['id']): r for r in js(fetch('s2data-66cd424b.js'))}


def diff(a, b):
    return [f for f in F if json.dumps(a.get(f), sort_keys=True) != json.dumps(b.get(f), sort_keys=True)]


diffs = sorted(i for i in set(pack) & set(cur) if diff(pack[i], cur[i]))
match_prev = [i for i in diffs if i in prev and not diff(pack[i], prev[i])]
neither = [i for i in diffs if i not in match_prev]
out = {
    'generated_utc': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
    'what': 'Step 2 CK rows in the served encrypted pack against the served s2data plaintext, by id and field',
    'pack': {'part': part['n'], 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'rows_2ck': len(pack)},
    'plaintext_current': {'file': cur_name, 'bytes': len(cur_raw), 'sha256': hashlib.sha256(cur_raw).hexdigest(), 'rows': len(cur)},
    'plaintext_previous': {'file': 's2data-66cd424b.js', 'rows': len(prev)},
    'fields_compared': list(F),
    'ids_only_in_pack': sorted(set(pack) - set(cur)),
    'ids_only_in_plaintext': sorted(set(cur) - set(pack)),
    'diverged_ids': diffs,
    'diverged_count': len(diffs),
    'pack_equals_previous_plaintext': match_prev,
    'pack_equals_neither': neither,
    'field_counts_pack_vs_current': dict(collections.Counter(f for i in diffs for f in diff(pack[i], cur[i]))),
}
open('/downloads/z299/_dev/pack-divergence-2026-12-14.json', 'w').write(json.dumps(out, indent=2) + '\n')
print('diverged', len(diffs), 'match_prev', len(match_prev), 'neither', len(neither))
print('field counts', out['field_counts_pack_vs_current'])
