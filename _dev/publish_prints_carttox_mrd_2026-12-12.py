#!/usr/bin/env python3
"""carttox and mrddiagnostics: the two rows that complete the twelve.

carttox is a REPRINT: dl:carttox.pdf is already served from an earlier build (909,972 B) and the
reprint replaces its bytes with the d65b8fbb build (canon 3eff68f3). The label is kept and a
dl:md-carttox.pdf row is added pointing at the SAME part, so the manifest's twelve keys all exist
while no label is removed and no bytes are duplicated.

mrddiagnostics is a FIRST print: new part, new dl:md- row.

usage: publish_prints_carttox_mrd_2026-12-12.py [--write]
"""
import argparse, base64, hashlib, json, os, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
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
    before = json.loads(raw)
    have = {f['k']: f for f in meta['files']}

    parts, rows = [], []

    def put(label, pdf_path):
        pdf = open(pdf_path, 'rb').read()
        iv = os.urandom(12)
        ct = AESGCM(key).encrypt(iv, pdf, None)
        n = sha(ct)[:16] + '.bin'
        if os.path.exists(os.path.join(ROOT, n)):
            raise SystemExit('STOP: part name %s already exists' % n)
        parts.append((n, ct))
        return {'k': label, 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': sha(ct)}, len(pdf)

    # carttox: reprint the existing label, then add the md- label on the same part
    row, pdfb = put('dl:carttox.pdf', '/tmp/printout/print-carttox.pdf')
    if 'dl:carttox.pdf' not in have:
        raise SystemExit('STOP: dl:carttox.pdf is not served, so this is not the reprint I think it is')
    print('  reprint    dl:carttox.pdf   %d -> %d B  part %s -> %s'
          % (have['dl:carttox.pdf']['sz'], row['sz'], have['dl:carttox.pdf']['n'], row['n']))
    if 'dl:md-carttox.pdf' in have:
        raise SystemExit('STOP: dl:md-carttox.pdf already exists')
    md = dict(row)
    md['k'] = 'dl:md-carttox.pdf'
    rows.append((row, 'replace'))
    rows.append((md, 'add'))

    # mrddiagnostics: first print
    row2, pdfb2 = put('dl:md-mrddiagnostics.pdf', '/tmp/printout/print-mrddiagnostics.pdf')
    if 'dl:md-mrddiagnostics.pdf' in have:
        raise SystemExit('STOP: dl:md-mrddiagnostics.pdf already exists')
    print('  first      dl:md-mrddiagnostics.pdf  %d B  part %s' % (row2['sz'], row2['n']))
    rows.append((row2, 'add'))

    for r, op in rows:
        if op == 'replace':
            have[r['k']].update({k: r[k] for k in ('n', 'iv', 'sz', 'h')})
        else:
            meta['files'].append(r)

    # containment: row by row, in place. Only the carttox row may differ and only two rows may be appended.
    bad = []
    old_rows = before['files']
    new_rows = meta['files']
    if len(new_rows) != len(old_rows) + 2:
        bad.append(('row count', '%d -> %d' % (len(old_rows), len(new_rows))))
    for i, old in enumerate(old_rows):
        if enc(old) != enc(new_rows[i]):
            if old['k'] != 'dl:carttox.pdf':
                bad.append((old['k'], 'changed but never named'))
    added = [x['k'] for x in new_rows[len(old_rows):]]
    if added != ['dl:md-carttox.pdf', 'dl:md-mrddiagnostics.pdf']:
        bad.append(('appended rows', added))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d rows changed (dl:carttox.pdf bytes), %d rows added; %d -> %d rows'
          % (1, 2, len(before['files']), len(meta['files'])))
    print('  rows added: dl:md-carttox.pdf, dl:md-mrddiagnostics.pdf')

    build = __import__('re').search(r'ha-build" content="(z\d+)"', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1)
    nxt = next_build(ROOT)
    print('  build      %s -> %s' % (build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    for n, ct in parts:
        open(os.path.join(ROOT, n), 'wb').write(ct)
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html.replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, meta.json, index.html, sw.js, version.json' % ', '.join(n for n, _ in parts))
    return 0


if __name__ == '__main__':
    sys.exit(main())
