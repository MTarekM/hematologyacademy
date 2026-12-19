import base64, gzip, json, subprocess, zlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
meta = json.load(open('/tmp/served-meta.json'))


def test(fam):
    ps = [x for x in meta['files'] if x['k'] == fam]
    print('== family', fam, 'parts', [(p['n'], p['sz']) for p in ps])
    plain = b''
    for p in ps:
        subprocess.run(['curl', '-sS', '-L', '--max-time', '110', '-o', '/tmp/t.bin', BASE + p['n']], capture_output=True)
        raw = open('/tmp/t.bin', 'rb').read()
        print('   fetched', p['n'], len(raw), 'of', p['sz'], 'match', len(raw) == p['sz'])
        plain += AESGCM(KEY).decrypt(base64.b64decode(p['iv']), raw, None)
    print('   concatenated plaintext', len(plain), 'head', plain[:4].hex())
    try:
        out = gzip.decompress(plain)
        print('   gzip ok ->', len(out), 'bytes; json:', type(json.loads(out)).__name__)
    except Exception as e:
        print('   gzip FAILED', type(e).__name__, str(e)[:80])
        d = zlib.decompressobj(31)
        out = d.decompress(plain)
        print('   partial inflate', len(out), 'bytes; eof', d.eof, 'unused', len(d.unused_data))
        try:
            obj = json.loads(out)
            print('   partial output parses as json', type(obj).__name__)
        except Exception as e2:
            print('   partial output does not parse:', type(e2).__name__)


test('x')
test('s')
