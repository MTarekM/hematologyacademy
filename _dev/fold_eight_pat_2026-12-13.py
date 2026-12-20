#!/usr/bin/env python3
"""Fold the eight pathology rows: set step "1" and strip the writer's working labels from option_notes.

usage: fold_eight_pat_2026-12-13.py [--write]

The eight (s1-pat-4337 to s1-pat-4344) arrived from block59 and block60 with no step field and with
option notes still carrying their working labels - "Holds: ...", "Fails because: ...". The final pair
of re-issued files carries the canonical step "1" and the same sentences with the labels stripped, and
the parent proved field by field that nothing else differs between my blocks and those files.

Gates: the served store hashes to its meta row; each row currently has step empty and option_notes
starting with one of the two labels; the replacement note equals the served note with the label removed
(so the sentence is provably unchanged); ug_strip_list.assert_clean passes before writing.
Containment: exactly eight rows differ, in step and option_notes only.
"""
import base64, datetime, gzip, hashlib, json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from ug_strip_list import assert_clean

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
IDS = ['s1-pat-%d' % n for n in range(4337, 4345)]
PAIR = ['/downloads/s1-pat-block59-4337-4340-publish-step1-2026-12-13-b54f57f8.json',
        '/downloads/s1-pat-block60-4341-4344-publish-step1-2026-12-13-ef609be9.json']
LABELS = ('Holds: ', 'Fails because: ')
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    label = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith('z') else 'z448'
    write = '--write' in sys.argv
    key = base64.b64decode(open(KEY).read().strip())
    meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
    srow = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    old_bin = srow['n']
    blob = urllib.request.urlopen(SITE + old_bin).read()
    if hashlib.sha256(blob).hexdigest() != srow['h']:
        raise SystemExit('STOP: the served store blob does not hash to its meta row')
    store = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(srow['iv']), blob, None)))
    by = {r['id']: r for r in store}
    print('store      c:ug-items %s, %d rows, %d B' % (old_bin, len(store), srow['sz']))

    want = {}
    for p in PAIR:
        d = json.load(open(p, encoding='utf-8'))
        rows = d if isinstance(d, list) else (d.get('rows') or d.get('items'))
        for r in rows:
            want[r['id']] = r
    if set(want) != set(IDS):
        raise SystemExit('STOP: the pair does not cover exactly the eight ids: %r' % sorted(set(want) ^ set(IDS)))

    bad = []
    for i in IDS:
        cur, new = by.get(i), want[i]
        if cur is None:
            bad.append((i, 'not in the served store'))
            continue
        if str(cur.get('step') or '').strip() != '':
            bad.append((i, 'step is already %r' % cur.get('step')))
        notes = cur.get('option_notes')
        def strip_one(n):
            for L in LABELS:
                if str(n).startswith(L):
                    return str(n)[len(L):]
            return None
        stripped_all = [strip_one(n) for n in notes] if isinstance(notes, list) else None
        lab = 'ok' if stripped_all is not None and all(x is not None for x in stripped_all) else None
        if lab is None:
            bad.append((i, 'option_notes carry a working label on every entry: %r' % (notes[:1] if notes else notes)))
        if str(new.get('step')) != '1':
            bad.append((i, 'the re-issue does not carry step "1"'))
        if lab:
            if json.dumps(stripped_all, ensure_ascii=False) != json.dumps(new['option_notes'], ensure_ascii=False):
                bad.append((i, 'the stripped notes are not the re-issue notes'))
    if bad:
        raise SystemExit('STOP: %d guard failure(s): %r' % (len(bad), bad[:5]))
    print('guards     %d of %d rows: step empty, notes labelled, and the label is the only difference' % (len(IDS), len(IDS)))

    before = {r['id']: json.dumps(r, ensure_ascii=False, sort_keys=True) for r in store}
    for i in IDS:
        by[i]['step'] = want[i]['step']
        by[i]['option_notes'] = want[i]['option_notes']
    diff = []
    for r in store:
        old = json.loads(before[r['id']])
        fields = sorted({k for k in set(r) | set(old)
                         if json.dumps(r.get(k), ensure_ascii=False, sort_keys=True) != json.dumps(old.get(k), ensure_ascii=False, sort_keys=True)})
        if fields:
            diff.append((r['id'], fields))
    if {i for i, _ in diff} != set(IDS) or any(set(f) - {'step', 'option_notes'} for _, f in diff):
        raise SystemExit('STOP: containment is not the eight rows in two fields: %r' % diff[:5])
    assert_clean(store, 'c:ug-items (build %s)' % label)
    print('contained  %d rows differ, fields step and option_notes only; assert_clean passed' % len(diff))

    new_raw = enc(store).encode()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(new_raw, mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('store out  %s -> %s (%d -> %d B)' % (old_bin, name, len(blob), len(ct)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, name), 'wb').write(ct)
    srow['n'], srow['iv'], srow['sz'], srow['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        idx.replace('content="%s"' % old_label, 'content="%s"' % label))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    if name not in b['emitted']:
        b['emitted'].append(name)
    b['sha256'][name] = h
    if old_bin not in b['retainedModules']:
        b['retainedModules'].append(old_bin)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
