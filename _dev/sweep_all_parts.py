import base64, gzip, json, subprocess, sys, zlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open('/tmp/served-meta.json'))
parts = meta['files']
JSON_FAMS = ('s', 'd', 'x')
RESULTS = '/tmp/part-sweep.json'

start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
end = int(sys.argv[2]) if len(sys.argv) > 2 else len(parts)

try:
    done = json.load(open(RESULTS))
except Exception:
    done = []

for p in parts[start:end]:
    rec = {'k': p['k'], 'n': p['n'], 'sz': p['sz'], 'h': p['h'][:16]}
    subprocess.run(['curl', '-sS', '-L', '--max-time', '45', '-o', '/tmp/p2.bin', BASE + p['n']], capture_output=True)
    raw = open('/tmp/p2.bin', 'rb').read()
    rec['fetched'] = len(raw)
    if len(raw) != p['sz']:
        rec['status'] = 'SHORT FETCH'
        done.append(rec)
        continue
    try:
        plain = AESGCM(KEY).decrypt(base64.b64decode(p['iv']), raw, None)
    except Exception as e:
        rec['status'] = 'DECRYPT FAILED: %s' % type(e).__name__
        done.append(rec)
        continue
    rec['plain'] = len(plain)
    if plain[:2] == b'\x1f\x8b':
        try:
            d = json.loads(gzip.decompress(plain))
            rec['status'] = 'ok json'
            rec['entries'] = len(d) if hasattr(d, '__len__') else 1
        except Exception as e:
            try:
                d = zlib.decompressobj(31).decompress(plain)
                rec['status'] = 'ok gzip-partial (%s)' % type(e).__name__
                rec['bytes_out'] = len(d)
            except Exception as e2:
                rec['status'] = 'GZIP FAILED: %s / %s' % (type(e).__name__, type(e2).__name__)
    else:
        rec['status'] = 'decrypt ok, not gzip (head %s)' % plain[:4].hex()
    done.append(rec)

json.dump(done, open(RESULTS, 'w'), indent=1)
print('swept', len(done), 'of', len(parts))
bad = [r for r in done if r['status'].startswith(('DECRYPT', 'GZIP', 'SHORT'))]
print('failures so far:', len(bad))
for r in bad[:8]:
    print('   ', r['k'], r['n'], r['sz'], r['h'], r['status'])
