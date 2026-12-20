#!/usr/bin/env python3
"""z456: fold 123 MRCP Part 1 additions, minting ak at intake where a row arrives without one.

usage: fold_mrcp_z456.py <incoming.json> <label> [--write]

Classes, each reported apart:
  statistics 84, cardiology 12, pacing 2, clinical pharmacology 25 - all row-level additions.
  ak mint: 14 incoming rows (the twelve cardiology and the two pacing) arrive with no ak. The MRCP
  convention is ak == the row's own id, and the rule is that an item entering the bank is keyed on ak,
  so the fold mints it here and names the ids.
Containment: every served row byte-identical, count = served + 123, no id collision, no duplicate.
"""
import base64, datetime, gzip, hashlib, json, os, re, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)


def main():
    path, label = sys.argv[1], sys.argv[2]
    write = '--write' in sys.argv
    inc = json.load(open(path, encoding='utf-8'))
    key = base64.b64decode(open(KEY).read().strip())
    meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
    row = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
    blob = urllib.request.urlopen(SITE + row['n']).read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the served MRCP blob does not hash to its meta row')
    served = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(row['iv']), blob, None)))
    sids = {r['id'] for r in served}
    print('served     %s, %d rows' % (row['n'], len(served)))
    ids = [r['id'] for r in inc]
    if len(set(ids)) != len(ids):
        raise SystemExit('STOP: duplicate ids inside the incoming set')
    clash = [i for i in ids if i in sids]
    if clash:
        raise SystemExit('STOP: %d ids already served: %r' % (len(clash), clash[:5]))
    minted = []
    for r in inc:
        if not str(r.get('ak') or '').strip():
            r['ak'] = r['id']
            minted.append(r['id'])
        if r['ak'] != r['id']:
            raise SystemExit('STOP: %s carries ak %r, not its own id' % (r['id'], r['ak']))
    print('class ak   %d rows minted ak = own id: %s' % (len(minted), ', '.join(minted[:6]) + (' ...' if len(minted) > 6 else '')))
    from collections import Counter
    print('class      by part %r' % dict(Counter(str(r.get('part')) for r in inc)))
    before = {r['id']: norm(r) for r in served}
    out = list(served) + [dict(r) for r in inc]
    untouched = sum(1 for r in out if r['id'] in before and norm(r) == before[r['id']])
    if untouched != len(served):
        raise SystemExit('STOP: %d served rows are not byte-identical' % (len(served) - untouched))
    p1 = sum(1 for r in out if str(r.get('part')) == '1')
    p2 = sum(1 for r in out if str(r.get('part')) == '2')
    print('contained  %d served byte-identical, +%d, %d -> %d | part1 %d, part2 %d'
          % (untouched, len(inc), len(served), len(out), p1, p2))
    new_raw = enc(out).encode()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(new_raw, mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('store out  %s -> %s (%d -> %d B)' % (row['n'], name, len(blob), len(ct)))
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, name), 'wb').write(ct)
    row['n'], row['iv'], row['sz'], row['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        idx.replace('content="%s"' % old_label, 'content="%s"' % label))
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    if name not in b['emitted']:
        b['emitted'].append(name)
    b['sha256'][name] = h
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json' % name)
    print('store sha  %s' % h)
    return 0


if __name__ == '__main__':
    sys.exit(main())
