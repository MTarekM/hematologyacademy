#!/usr/bin/env python3
"""Print the ITEM COUNT behind every c: label at the moment a publish writes them.

A c: label is ciphertext, so a byte delta is all anyone without the key can see - which is how a
pack can lose items and look like a smaller file. The writer has the key, so the writer prints the
count. usage: from count_packs import log_counts; log_counts(ROOT, KEYFILE)
"""
import base64, gzip, json, os


def log_counts(root, keyfile):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open(keyfile).read().strip())
    meta = json.load(open(os.path.join(root, 'meta.json')))
    rows = []
    for f in meta['files']:
        if not f['k'].startswith('c:'):
            continue
        try:
            plain = AESGCM(key).decrypt(base64.b64decode(f['iv']),
                                        open(os.path.join(root, f['n']), 'rb').read(), None)
            data = json.loads(gzip.decompress(plain))
            n = len(data) if isinstance(data, list) else len(data.get('items') or data.get('rows') or data)
            rows.append((f['k'], n, f['sz'], f['n']))
        except Exception as e:
            rows.append((f['k'], 'unreadable: %s' % e, f['sz'], f['n']))
    print('counts        %d c: labels' % len(rows))
    for k, n, sz, name in rows:
        print('  %-16s %6s items | %9d B | %s' % (k, n, sz, name))
    return rows
