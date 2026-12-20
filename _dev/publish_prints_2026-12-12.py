#!/usr/bin/env python3
"""Publish the seven transplant prints as dl: rows.

For each print: encrypt the PDF with the site's content key, write the part at the site root,
and append a meta.json row {k, n, iv, sz, h}. Nothing else in meta.json moves, and the cache key
the entry now uses hashes only the d:/x: rows, so adding dl: rows does not rotate a client's store.

usage: publish_prints_2026-12-12.py [--write]
"""
import argparse, base64, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
PRINTS = ['mobilisation', 'supportive', 'pulmonary', 'fungal', 'viral', 'survivorship', 'maintenance']
sha = lambda b: hashlib.sha256(b).hexdigest()
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    key = base64.b64decode(open(KEYPATH).read().strip())
    raw = open(os.path.join(ROOT, 'meta.json'), encoding='utf-8').read()
    meta = json.loads(raw)
    if enc(meta) != raw:
        raise SystemExit('STOP: meta.json does not re-serialise byte for byte')
    have = {f['k'] for f in meta['files']}
    new_rows, artefacts, report = [], [], []
    for k in PRINTS:
        dl_key = 'dl:md-%s.pdf' % k
        if dl_key in have:
            raise SystemExit('STOP: %s already exists' % dl_key)
        p = '/tmp/printout/print-%s.pdf' % k
        pdf = open(p, 'rb').read()
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, pdf, None)
        n = sha(ct)[:16] + '.bin'
        if os.path.exists(os.path.join(ROOT, n)):
            raise SystemExit('STOP: part name %s already exists' % n)
        row = {'k': dl_key, 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': sha(ct)}
        new_rows.append(row); artefacts.append((n, ct))
        report.append((k, dl_key, len(pdf), len(ct), sha(pdf)[:16], n))
        print('  %-13s %-24s pdf %8d B -> part %8d B  %s' % (k, dl_key, len(pdf), len(ct), n))
    meta['files'].extend(new_rows)
    body = enc(meta)
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('content="%s"' % build, 'content="%s"' % nxt)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw or build in html2:
        raise SystemExit('STOP: build bump failed')
    print('meta %d -> %d rows | build %s -> %s' % (len(meta['files']) - len(new_rows), len(meta['files']), build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    for n, ct in artefacts:
        open(os.path.join(ROOT, n), 'wb').write(ct)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(body)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    json.dump(report, open('/tmp/print_publish_report.json', 'w'))
    print('written %d parts, meta.json, index.html, sw.js, version.json' % len(artefacts))
    return 0


if __name__ == '__main__':
    sys.exit(main())
