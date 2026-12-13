#!/usr/bin/env python3
"""Fold two MRCP addition classes into c:mrcp-items, with one field fill on the first.

usage: fold_mrcp_additions_z453.py <p2.json> <p2_sha> <p1.json> <p1_sha> <label> [--write]

Class A  335 row-level additions (Part 2 gap331), ids absent from the served bank.
Class B  169 row-level additions (Part 1 stat fold, cut against tonight's head).
Class C  chapter fill on the incoming 335 only: the served convention for an authored row is
         chapter "academy" (4,265 of 5,165 served rows carry it). 301 arrive empty, 34 arrive
         carrying a group label; both become "academy" and the 34 are listed with their old value.

Containment: every served row byte-identical, final count = served + 504, no id collision, no
duplicate inside either payload, ak present and equal to the row's own id on every incoming row.
"""
import base64, datetime, gzip, hashlib, json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)


def rows_of(path, want, what):
    raw = open(path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        raise SystemExit('STOP: %s sha %s is not the pinned %s' % (what, got, want))
    d = json.loads(raw)
    rows = d['rows'] if isinstance(d, dict) and 'rows' in d else (d['items'] if isinstance(d, dict) and 'items' in d else d)
    print('payload    %-6s sha %s | %d rows' % (what, got[:16], len(rows)))
    return rows


def main():
    p2p, p2s, p1p, p1s, label = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
    write = '--write' in sys.argv
    A = rows_of(p2p, p2s, 'part2')
    B = rows_of(p1p, p1s, 'part1')
    key = base64.b64decode(open(KEY).read().strip())
    meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
    srow = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
    blob = urllib.request.urlopen(SITE + srow['n']).read()
    if hashlib.sha256(blob).hexdigest() != srow['h']:
        raise SystemExit('STOP: the served MRCP blob does not hash to its meta row')
    served = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(srow['iv']), blob, None)))
    print('served     %s, %d rows, %d B, sha %s' % (srow['n'], len(served), len(blob), hashlib.sha256(blob).hexdigest()[:16]))
    sids = {r['id'] for r in served}
    if len(sids) != len(served):
        raise SystemExit('STOP: the served bank carries duplicate ids')

    for name, rows, want_fields in (('part2', A, 21), ('part1', B, 17)):
        ids = [r['id'] for r in rows]
        if len(set(ids)) != len(ids):
            raise SystemExit('STOP: %s carries duplicate ids' % name)
        clash = [i for i in ids if i in sids]
        if clash:
            raise SystemExit('STOP: %s has %d ids already served: %r' % (name, len(clash), clash[:5]))
        noak = [r['id'] for r in rows if 'ak' not in r or not str(r.get('ak') or '').strip()]
        if noak:
            raise SystemExit('STOP: %s rows with no ak: %r' % (name, noak[:5]))
        badak = [r['id'] for r in rows if r['ak'] != r['id']]
        if badak:
            raise SystemExit('STOP: %s rows whose ak is not their own id: %r' % (name, badak[:5]))
        widths = {len(r) for r in rows}
        print('class %s  %d rows, ids absent, ak == own id, %s fields' % (name, len(rows), sorted(widths)))

    if {r['id'] for r in A} & {r['id'] for r in B}:
        raise SystemExit('STOP: the two payloads share ids')

    # class C: chapter fill on the incoming part 2 rows, against the served convention
    empty = [r for r in A if not str(r.get('chapter') or '').strip()]
    labelled = [r for r in A if str(r.get('chapter') or '').strip() and r['chapter'] != 'academy']
    already = [r for r in A if r.get('chapter') == 'academy']
    if len(empty) + len(labelled) + len(already) != len(A):
        raise SystemExit('STOP: the chapter census does not add up')
    print('class C    %d empty, %d carrying a group label, %d already academy' % (len(empty), len(labelled), len(already)))
    old_values = sorted((r['id'], r['chapter']) for r in labelled)
    for r in empty + labelled:
        r['chapter'] = 'academy'
    if any(r['chapter'] != 'academy' for r in A):
        raise SystemExit('STOP: the fill did not land on every incoming part 2 row')

    before = {r['id']: norm(r) for r in served}
    out = list(served) + [dict(r) for r in A] + [dict(r) for r in B]
    untouched = sum(1 for r in out if r['id'] in before and norm(r) == before[r['id']])
    if untouched != len(served):
        raise SystemExit('STOP: %d of %d served rows are not byte-identical' % (len(served) - untouched, len(served)))
    if len(out) != len(served) + len(A) + len(B):
        raise SystemExit('STOP: row count is not the sum of the parts')
    p1 = sum(1 for r in out if str(r.get('part')) == '1')
    p2 = sum(1 for r in out if str(r.get('part')) == '2')
    print('contained  %d served rows byte-identical, +%d, %d -> %d | part 1 %d -> %d, part 2 %d -> %d'
          % (untouched, len(A) + len(B), len(served), len(out),
             sum(1 for r in served if str(r.get('part')) == '1'), p1,
             sum(1 for r in served if str(r.get('part')) == '2'), p2))

    new_raw = enc(out).encode()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(new_raw, mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('store out  %s -> %s (%d -> %d B)' % (srow['n'], name, len(blob), len(ct)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('label      %s -> %s' % (old_label, label))
    print('34-list    %s' % json.dumps([{'id': i, 'was': v} for i, v in old_values], ensure_ascii=False))
    if not write:
        print('\ndry run: nothing written')
        return 0
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, name), 'wb').write(ct)
    srow['n'], srow['iv'], srow['sz'], srow['h'] = name, base64.b64encode(iv).decode(), len(ct), h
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
    if srow['n'] != name and srow['n'] not in b['retainedModules']:
        pass
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
