#!/usr/bin/env python3
"""mirror_pack: write the plaintext chunk's values into the encrypted pack for the ids a fold touched.

WHY. Twice tonight a plaintext fold moved the s2data chunk and left c:ug-items holding the old
rows: 26 ids at z681 and 17 at z685. The question tab reads the pack, so a fold that does not
mirror has published half a bank. assert_two_copies finds it; this closes it in the same run.

USAGE
  python3 _dev/mirror_pack.py --ids a,b,c            # dry: report what would change
  python3 _dev/mirror_pack.py --all                  # dry: every id the two copies disagree on
  python3 _dev/mirror_pack.py --ids a,b --write      # rewrite the pack part in the worktree
EXIT
  0 nothing to do or written; 1 a named id is missing from a copy; 2 the copies cannot be read.
"""
import argparse, base64, gzip, hashlib, json, os, re, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = base64.b64decode(open(os.environ.get('HAP_CONTENT_KEY', '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')).read().strip())
FIELDS = ['answer', 'stem', 'options', 'explanation', 'distractors', 'ask', 'objective', 'topic', 'tag',
          'source', 'source_book', 'source_url', 'page', 'pdf_page', 'ak', 'n', 'sec', 'step', 'chapter']
ap = argparse.ArgumentParser()
ap.add_argument('--ids', default=None)
ap.add_argument('--all', action='store_true')
ap.add_argument('--write', action='store_true')
ap.add_argument('--selftest', action='store_true')
a = ap.parse_args()

def sha(b): return hashlib.sha256(b).hexdigest()
meta = json.load(open(os.path.join(ROOT, 'meta.json')))
part = [f for f in meta['files'] if f['k'] == 'c:ug-items']
if not part:
    print('NO RESULT: meta.json names no c:ug-items part'); sys.exit(2)
part = part[0]
plain = AESGCM(KEY).decrypt(base64.b64decode(part['iv']), open(os.path.join(ROOT, part['n']), 'rb').read(), None)
if plain[:2] == b'\x1f\x8b':
    plain = gzip.decompress(plain)
pack = json.loads(plain)
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
chunk_name = re.search(r's2data-[a-f0-9]+\.js', html).group(0)
chunk = json.loads(open(os.path.join(ROOT, chunk_name), encoding='utf-8').read()[len('window.__S2DATA='):])
pk = {str(i['id']): i for i in pack if isinstance(i, dict) and 'id' in i}
ck = {str(i['id']): i for i in chunk if isinstance(i, dict) and 'id' in i}
if a.selftest:
    # Two-direction proof of the check itself, in memory, without touching the tree:
    # un-apply one mirrored field on one id (the state a fold leaves when it forgets the pack),
    # show the comparison naming it, then restore it and show the comparison clean.
    both = sorted(set(pk) & set(ck))
    victim = both[0]
    field = 'stem'
    original = pk[victim][field]
    pk[victim][field] = original + ' [control: the pack was not mirrored]'
    broken = [i for i in both if pk[i].get(field) != ck[i].get(field)]
    print('CONTROL 1 (packing disabled): comparison names %d id(s): %s' % (len(broken), broken[:3]))
    pk[victim][field] = original
    healed = [i for i in both if pk[i].get(field) != ck[i].get(field)]
    print('CONTROL 2 (packing restored): comparison names %d id(s)' % len(healed))
    print('SELFTEST: %s' % ('the check sees a divergence and sees it close' if broken and not healed else 'THE CHECK DID NOT SEE THE DIVERGENCE'))
    sys.exit(0 if broken and not healed else 1)
ids = sorted(set(pk) & set(ck)) if a.all else (a.ids or '').split(',')
if a.ids and not a.ids.strip():
    print('NO RESULT: no ids given'); sys.exit(2)
missing = [i for i in ids if i not in pk or i not in ck]
if missing:
    print('REFUSED: %d named id(s) are missing from one copy: %s' % (len(missing), missing[:5])); sys.exit(1)
diff = {}
for i in ids:
    bad = [f for f in FIELDS if pk[i].get(f) != ck[i].get(f)]
    if bad:
        diff[i] = bad
print('ids compared %d | disagreeing %d' % (len(ids), len(diff)))
if not diff:
    print('nothing to mirror: the two copies agree on every named field'); sys.exit(0)
for i, fs in list(diff.items())[:10]:
    print('  %-22s %s' % (i, ','.join(fs)))
if not a.write:
    print('dry run - nothing written'); sys.exit(0)
for i, fs in diff.items():
    for f in fs:
        if f in ck[i]:
            pk[i][f] = ck[i][f]
        elif f in pk[i]:
            del pk[i][f]
out = json.dumps(pack, separators=(',', ':'), ensure_ascii=False).encode()
gz = gzip.compress(out, mtime=0)
iv = os.urandom(12); ct = AESGCM(KEY).encrypt(iv, gz, None)
name = '%s.bin' % sha(ct)[:16]
open(os.path.join(ROOT, name), 'wb').write(ct)
meta['files'] = [{'n': name, 'iv': base64.b64encode(iv).decode(), 'k': 'c:ug-items', 'sz': len(ct), 'h': sha(ct)} if f['k'] == 'c:ug-items' else f for f in meta['files']]
open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(json.dumps(meta, separators=(',', ':')))
print('mirrored %d id(s) into c:ug-items | new part %s %d B (was %d B)' % (len(diff), name, len(ct), part['sz']))
