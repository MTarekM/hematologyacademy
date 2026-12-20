#!/usr/bin/env python3
"""Compare the app's compiled image index with the store's, id by id and triple by triple."""
import base64, collections, gzip, json, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def store_index():
    meta = json.load(open(ROOT + '/meta.json'))
    ps = [x for x in meta['files'] if x['k'] == 'd']
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
    return json.loads(gzip.decompress(buf))['morph/ashindex']['ashIndex']


def main():
    store = store_index()
    compiled = json.load(open('/tmp/compiled_ashindex.json'))
    print('store rows %d | compiled rows %d' % (len(store), len(compiled)))
    si = {str(r['id']): r for r in store}
    ci = {str(r['id']): r for r in compiled}
    print('store ids %d | compiled ids %d | store ids missing from compiled %d | compiled only %d'
          % (len(si), len(ci), len(set(si) - set(ci)), len(set(ci) - set(si))))
    triple = lambda r: (str(r.get('k')), str(r.get('o')), str(r.get('l')))
    same = diff = 0
    examples = []
    for i in sorted(set(si) & set(ci)):
        a, b = triple(si[i]), triple(ci[i])
        if a == b:
            same += 1
        else:
            diff += 1
            if len(examples) < 5:
                examples.append((i, a, b))
    print('triples equal %d | different %d' % (same, diff))
    for e in examples:
        print('   id %s store %s vs compiled %s' % e)
    # what does the compiled row carry in those fields at all
    print('compiled row keys:', sorted(compiled[0]))
    k = list(ci)[0]
    print('compiled sample:', json.dumps(ci[k])[:200])


if __name__ == '__main__':
    sys.exit(main())
