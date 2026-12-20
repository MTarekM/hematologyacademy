#!/usr/bin/env python3
"""Strip NICE wording from served MRCP rows and leave a citation behind.

WHY, IN NICE'S OWN WORDS, checked 14 December 2026 at
https://www.nice.org.uk/reusing-our-content/nice-uk-open-content-licence ("NICE UK open content
licence"). The licence grants a "United Kingdom-only, royalty-free, perpetual, non-exclusive
licence" (clause 5), and the list of what "this licence does not cover permissions for" opens with
"Using the Information outside of the United Kingdom or making it or any information derived from
it available to users outside the United Kingdom" (clause 1). Clause 8 repeats it: the licensee may
not "allow, publish, make available or share the information, or any content derived from the
information with users outside the United Kingdom".

A field in the served JSON is available to a browser anywhere whether or not a card renders it, so
a served quote, or a statement derived from the quote, is a distribution outside the UK and outside
the licence. So on every row whose provenance names NICE, the quoted recommendation is removed and
a citation_only object is written in its place. source, source_page and source_url are untouched:
a locator is not a reproduction, and removing it would cost a student the ability to check the fact.

DO NOT RESTORE THESE QUOTES. A note in this programme on 11 December 2026 said NICE was citable;
the licence page was read on 14 December and the note was wrong. A restore of fact_source on 169
MRCP Part 2 rows was applied and reverted the same day (z503, reverted in z504) because all 169
carried a citation_only standing where the quote had been. Check what stands in a field's place
before restoring the field.

Clause 8 also forbids amending or adapting the wording or structure of any published individual
NICE guidance recommendation, so a paraphrase of a recommendation is not a safe substitute for the
quote; both are outside the licence for a reader outside the UK.

The two operations are ONE operation: the build refuses any row that would end with neither the
quote nor a citation.

usage: strip_nice_2026-12-12.py [--write]
"""
import base64, collections, gzip, hashlib, json, os, re, sys, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
KEYNAME = 'c:mrcp-items'
WRITE = '--write' in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()


def b64d(s):
    s = s.replace('-', '+').replace('_', '/')
    s += '=' * ((4 - len(s) % 4) % 4)
    return base64.b64decode(s)


def isnice(x):
    blob = json.dumps({k: x.get(k) for k in ('fact_source', 'source', 'source_url', 'source_page', 'source_rec')},
                      ensure_ascii=False).lower()
    return 'nice' in blob


def citation(x):
    src = x.get('source') or ''
    m = re.search(r'\b(NG\d+|CG\d+|QS\d+|TA\d+|PH\d+|IPG\d+)\b', src)
    code = m.group(1) if m else None
    rec = None
    m2 = re.search(r'recommendation\s+([0-9][0-9.]*)', src)
    if m2:
        rec = m2.group(1)
    elif x.get('source_rec'):
        rec = str(x['source_rec'])
    out = {'kind': 'guideline_recommendation'}
    if code:
        out['guideline_code'] = code
    if rec:
        out['recommendation'] = rec
    # guideline_version, read_by and read_at are not recorded on these rows; absent is honest
    return out


def main():
    key = b64d(open(KEYFILE).read().strip())
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    files = meta['files']
    i = [j for j, f in enumerate(files) if f['k'] == KEYNAME][0]
    r = files[i]
    served = gzip.decompress(AESGCM(key).decrypt(b64d(r['iv']), open(os.path.join(ROOT, r['n']), 'rb').read(), None))
    rows = json.loads(served)
    print('served blob   %s, %d rows, %d B json' % (r['n'], len(rows), len(served)))
    before = json.loads(json.dumps(rows))

    nice = [x for x in rows if x.get('fact_source') and isnice(x)]
    print('NICE rows     %d of %d rows carrying fact_source' % (len(nice), sum(1 for x in rows if x.get('fact_source'))))
    if not nice:
        raise SystemExit('REFUSING: no NICE rows found - the selector would remove nothing')

    print('\nPER ROW  id | page | quote removed | chars | source/source_page/source_url unchanged')
    total_chars = 0
    for x in nice:
        q = x.get('fact_source') or ''
        keep = {k: x.get(k) for k in ('source', 'source_page', 'source_url')}
        # replace the field IN PLACE so the row's key order is preserved: a reordered row is a
        # different serialisation, and the containment proof below is byte-for-byte
        cit = citation(x)
        rebuilt = {}
        for k, v in x.items():
            if k == 'fact_source':
                rebuilt['citation_only'] = cit
            else:
                rebuilt[k] = v
        x.clear()
        x.update(rebuilt)
        if keep != {k: x.get(k) for k in ('source', 'source_page', 'source_url')}:
            raise SystemExit('REFUSING: %s lost a locator field' % x['id'])
        if not x.get('citation_only', {}).get('guideline_code'):
            raise SystemExit('REFUSING: %s would end with no guideline_code' % x['id'])
        total_chars += len(q)
        print('  %-16s %-6s %-5s %5d  %s' % (x['id'], x.get('source_page'), 'yes', len(q),
                                              'unchanged' if keep == {k: x.get(k) for k in ('source', 'source_page', 'source_url')} else 'CHANGED'))
    print('  rows %d, characters of NICE wording removed %d' % (len(nice), total_chars))
    empty = [x['id'] for x in rows if not x.get('fact_source') and not x.get('citation_only') and x['id'] in {y['id'] for y in nice}]
    print('  rows ending with neither a quote nor a citation: %d %s' % (len(empty), empty[:5]))
    if empty:
        raise SystemExit('REFUSING: a row would end with neither')

    print('\nCONTAINMENT')
    byq = {z['id']: z.get('fact_source') for z in before}
    undo = []
    for y in rows:
        if 'citation_only' in y and y['id'] in byq:
            rebuilt = {}
            for k, v in y.items():
                if k == 'citation_only':
                    rebuilt['fact_source'] = byq[y['id']]
                else:
                    rebuilt[k] = v
            undo.append(rebuilt)
        else:
            undo.append(y)
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode()
    print('  restoring the quotes and dropping citation_only reproduces the served JSON: %s'
          % (enc(undo) == served))
    if enc(undo) != served:
        raise SystemExit('REFUSING: not contained')

    print('\nGATES')
    print('  rows %d (unchanged) | rows carrying citation_only %d | rows carrying fact_source %d'
          % (len(rows), sum(1 for x in rows if 'citation_only' in x), sum(1 for x in rows if x.get('fact_source'))))
    print('  keys added: citation_only | keys removed from rows: fact_source on %d rows' % len(nice))

    gz = gzip.compress(enc(rows), 9)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gz, None)
    n = sha(ct)[:16] + '.bin'
    row = {'k': KEYNAME, 'n': n, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': sha(ct)}
    files2 = list(files)
    files2[i] = row
    print('  blob %d -> %d B encrypted | %s -> %s' % (r['sz'], len(ct), r['n'], n))

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
    nxtbuild = 'z%d' % (int(build[1:]) + 1)
    print('  build %s -> %s' % (build, nxtbuild))
    if not WRITE:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, n), 'wb').write(ct)
    json.dump({'v': meta.get('v'), 'files': files2}, open(os.path.join(ROOT, 'meta.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxtbuild))
    html2 = html.replace('content="%s"' % build, 'content="%s"' % nxtbuild)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    entry = re.search(r'name="ha-entry" content="([^"]+)"', html).group(1)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump({'build': nxtbuild, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': nxtbuild, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    print('written %s, meta.json, index.html, sw.js, version.json, build.json' % n)


if __name__ == '__main__':
    main()
