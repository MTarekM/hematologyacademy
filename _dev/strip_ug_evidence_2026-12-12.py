#!/usr/bin/env python3
"""The gate over the SERVED c:ug-items part: it must carry no strip-list field.

usage: strip_ug_evidence_2026-12-12.py        (check only; exits 1 when the part is dirty)

This script used to strip evidence and evidence_second and write a new build. It no longer writes.
A silent strip leaves the next reader unable to tell whether the field was absent upstream or removed
here, so the writers of this part assert absence instead (ug_strip_list.assert_clean) and refuse to
write a part that carries a strip-list field. This script is that same assertion run against the
SERVED part, so the answer is about what a reader downloads, not about a working file.

Strip list: fact_source, evidence, evidence_second. See ug_strip_list.py for the ruling and the words
it was given in.
"""
import base64, gzip, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from ug_strip_list import STRIP, carried

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def main():
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the blob on disk does not hash to the meta row')
    plain = gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), blob, None))
    items = json.loads(plain)
    build = re.search(r'ha-build" content="(z\d+)"',
                      open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1)
    print('served     c:ug-items %s, %d items, %d B, build %s' % (row['n'], len(items), row['sz'], build))

    c = carried(items)
    for f in STRIP:
        ids = c.get(f, [])
        print('  %-16s on %d row(s)%s' % (f, len(ids), (': ' + ', '.join(ids)) if ids else ''))
    if c:
        print('\nDIRTY: the served part carries %d strip-list field instance(s) across %d row(s).'
              % (sum(len(v) for v in c.values()), len({i for v in c.values() for i in v})))
        print('Clear them in a named step that records the ids, at the next build that touches this part.')
        return 1
    print('\nCLEAN: no strip-list field on any of the %d served rows.' % len(items))
    return 0


if __name__ == '__main__':
    sys.exit(main())
