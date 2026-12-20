#!/usr/bin/env python3
"""Apply the page-store lane's re-anchor values to the served MRCP rows.

The 14 rows get the citation_only object the page-store lane built from the stored pages, which
carries the recommendation number read out of the page and the version string taken from it. That
supersedes the object my strip derived from the item's own source line, because theirs has the
better provenance for these rows. The four refused rows get nothing: they name NG33 without a
recommendation number, and inventing one would be a fabricated locator.

usage: apply_nice_reanchor_2026-12-12.py --patch F [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
KEYNAME = 'c:mrcp-items'
sha = lambda b: hashlib.sha256(b).hexdigest()


def b64d(s):
    s = s.replace('-', '+').replace('_', '/')
    s += '=' * ((4 - len(s) % 4) % 4)
    return base64.b64decode(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--patch', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    key = b64d(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    i = [j for j, f in enumerate(files) if f['k'] == KEYNAME][0]
    r = files[i]
    served = gzip.decompress(AESGCM(key).decrypt(b64d(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None))
    rows = json.loads(served)
    by = {x.get('id'): x for x in rows}
    print('served blob %s, %d rows' % (r['n'], len(rows)))

    p = json.load(open(a.patch, encoding='utf-8'))
    print('patch counts  %s' % p.get('counts'))
    overlap = 0
    for row in p['re_anchor']:
        it = by.get(row['id'])
        if it is None:
            raise SystemExit('REFUSING: %s is not in the served bank' % row['id'])
        had = 'citation_only' in it
        if had:
            overlap += 1
        cit = dict(row['citation_only'])
        # replace in place so the row's key order does not move
        if had:
            it['citation_only'] = cit
        else:
            it['citation_only'] = cit
        print('  %-18s %-6s rec %-8s version %s | already carried citation_only: %s'
              % (row['id'], cit.get('guideline_code'), cit.get('recommendation'),
                 (cit.get('guideline_version') or '')[:28], had))
    print('  rows applied %d, of which already carried a citation_only: %d' % (len(p['re_anchor']), overlap))
    for row in p['refused']:
        it = by.get(row['id'])
        state = 'citation_only present' if it and 'citation_only' in it else 'no citation_only'
        print('  REFUSED %-18s %s | untouched (%s)' % (row['id'], row.get('refused', '')[:60], state))

    print('\nGATES')
    print('  rows %d | with citation_only %d | with fact_source %d'
          % (len(rows), sum(1 for x in rows if 'citation_only' in x), sum(1 for x in rows if x.get('fact_source'))))
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode()
    gz = gzip.compress(enc(rows), 9)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    n = sha(ct)[:16] + '.bin'
    row = {'k': KEYNAME, 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': sha(ct)}
    files2 = list(files)
    files2[i] = row
    print('  blob %d -> %d B | %s -> %s' % (r['sz'], len(ct), r['n'], n))
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
    nxt = 'z%d' % (int(build[1:]) + 1)
    print('  build %s -> %s' % (build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, n), 'wb').write(ct)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html.replace('content="%s"' % build, 'content="%s"' % nxt))
    entry = re.search(r'name="ha-entry" content="([^"]+)"', html).group(1)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump({'build': nxt, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': nxt, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    print('written %s, meta.json, index.html, sw.js, version.json, build.json' % n)


if __name__ == '__main__':
    main()
