"""Family-level sweep: every part fetched at its stated size, decrypted, and each family reassembled.

Parts of one family are slices of one stream, so a part is only parseable when its family is
concatenated in meta order. Per-part gzip attempts report false failures on every non-final slice.
"""
import base64, collections, gzip, json, subprocess

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open('/tmp/served-meta.json'))
fams = collections.OrderedDict()
for p in meta['files']:
    fams.setdefault(p['k'], []).append(p)

results = []
for fam, ps in fams.items():
    plain = b''
    bad = None
    for p in ps:
        subprocess.run(['curl', '-sS', '-L', '--max-time', '110', '-o', '/tmp/f.bin', BASE + p['n']], capture_output=True)
        raw = open('/tmp/f.bin', 'rb').read()
        if len(raw) != p['sz']:
            bad = 'SHORT FETCH %s %d of %d' % (p['n'], len(raw), p['sz'])
            break
        try:
            plain += AESGCM(KEY).decrypt(base64.b64decode(p['iv']), raw, None)
        except Exception as e:
            bad = 'DECRYPT %s %s' % (p['n'], type(e).__name__)
            break
    if bad:
        results.append((fam, len(ps), 'FAIL ' + bad))
        continue
    if plain[:2] == b'\x1f\x8b':
        try:
            d = json.loads(gzip.decompress(plain))
            results.append((fam, len(ps), 'ok json %s' % (type(d).__name__), len(d) if hasattr(d, '__len__') else 1, len(plain)))
        except Exception as e:
            results.append((fam, len(ps), 'FAIL GZIP %s' % type(e).__name__))
    else:
        results.append((fam, len(ps), 'ok binary head %s' % plain[:4].hex(), None, len(plain)))

fails = [r for r in results if r[2].startswith('FAIL')]
print('families', len(results), 'parts', sum(r[1] for r in results))
print('failures', len(fails))
for f in fails:
    print('   ', f)
kinds = collections.Counter(r[2].split()[1] for r in results)
print('by kind', dict(kinds))
print('json families', sum(1 for r in results if r[2].startswith('ok json')),
      'binary families', sum(1 for r in results if r[2].startswith('ok binary')))
