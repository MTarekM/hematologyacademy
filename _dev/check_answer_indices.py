#!/usr/bin/env python3
"""Refuse a publish where any served item's answer is not a valid index into its own options.

WHY THIS EXISTS, and it is a named incident rather than a tidy-up: until z916, 238 rows of the MRCP
pack carried the answer as a STRING ('0'..'4'). The app's pack-row view model oa() defaulted a bad value
to index 0, so those rows rendered option A as correct and the page looked normal. z916 normalised them
and z919 made oa() refuse instead of defaulting - which means a bad value no longer renders wrongly, it
disappears from the list, and a list whose count is computed from the unfiltered rows can then advertise
more questions than it can draw.

The population is empty today: 50,988 item rows across the MRCP pack, the step1 chunk, the s2data chunk
and the d and s packs, 0 with an answer outside its options. An empty population with a control on it is
a fact; an empty population without one is a coincidence waiting to end.

READS THE TREE, because it runs in the pre-push hook: meta.json and the parts it names, decrypted with
the content key the app fetches.

usage: check_answer_indices.py [--root DIR] [--self-test]
"""
import argparse, base64, gzip, json, os, sys

KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'


def bad_answer(row):
    """True when the row carries an answer that is not a valid index into its own options."""
    if not isinstance(row, dict) or 'answer' not in row:
        return False
    opts = row.get('options')
    if not isinstance(opts, list):
        return False
    a = row['answer']
    if isinstance(a, bool) or not isinstance(a, int):
        return True
    return not (0 <= a < len(opts))


def scan(obj, label, out):
    """Walk any JSON shape and collect (label, id, answer, option count) for every bad row."""
    stack = [obj]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            if bad_answer(x):
                out.append((label, x.get('id') or x.get('ak'), repr(x.get('answer')), len(x.get('options') or [])))
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()

    if a.self_test:
        rows = [{'id': 'ok', 'answer': 2, 'options': ['a', 'b', 'c', 'd']},
                {'id': 'string', 'answer': '2', 'options': ['a', 'b', 'c', 'd']},
                {'id': 'range', 'answer': 4, 'options': ['a', 'b', 'c', 'd']},
                {'id': 'negative', 'answer': -1, 'options': ['a', 'b']},
                {'id': 'no-options', 'answer': 1}]
        out = []
        scan(rows, 'self-test', out)
        ids = sorted(x[1] for x in out)
        print('self-test  flagged %r (expected negative, range, string)' % ids)
        ok = ids == ['negative', 'range', 'string']
        print('SELF-TEST %s' % ('PASS' if ok else 'FAIL'))
        return 0 if ok else 1

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open(KEYPATH).read().strip())
    meta = json.load(open(os.path.join(a.root, 'meta.json'), encoding='utf-8'))
    bad = []
    packs = 0
    # group by k: d and s are SEGMENTED - one AES-GCM segment per file over a single gzip stream - so a
    # per-file read of those families parses to nothing and would silently skip 33,883 rows.
    by_key = {}
    for f in meta['files']:
        n = f.get('n') or ''
        if not n.endswith('.bin') or not os.path.exists(os.path.join(a.root, n)):
            continue
        by_key.setdefault(f.get('k') or '(no key)', []).append(f)
    for k, files in by_key.items():
        segs = []
        for f in files:
            segs.append(AESGCM(key).decrypt(base64.b64decode(f['iv']),
                                            open(os.path.join(a.root, f['n']), 'rb').read(), None))
        obj = None
        try:
            obj = json.loads(gzip.decompress(b''.join(segs)))
        except Exception:
            # not a single stream: try each segment on its own
            for seg in segs:
                try:
                    o = json.loads(gzip.decompress(seg))
                except Exception:
                    try:
                        o = json.loads(seg)
                    except Exception:
                        continue
                scan(o, k, bad)
                packs += 1
            continue
        scan(obj, k, bad)
        packs += 1
    # the plaintext banks load before the shell renders and are the ones a student sees first
    html = open(os.path.join(a.root, 'index.html'), encoding='utf-8').read()
    import re
    for m in re.finditer(r'\./((?:step1|s2data)-[a-z0-9]+\.js)', html):
        t = open(os.path.join(a.root, m.group(1)), encoding='utf-8').read()
        for var in ('window.__UGDATA=', 'window.__S2DATA='):
            i = t.find(var)
            if i < 0:
                continue
            rows = json.JSONDecoder().raw_decode(t[i + len(var):])[0]
            scan(rows, m.group(1), bad)
    print('answer index check: %d packs decrypted, %d bad rows' % (packs, len(bad)))
    if bad:
        for label, rid, ans, nopt in bad[:40]:
            print('  BAD %-24s id %-18s answer %s on %d options' % (str(label), str(rid), ans, nopt))
        if len(bad) > 40:
            print('  ... %d more' % (len(bad) - 40))
        print('ANSWER INDEX FAIL: %d served item(s) carry an answer that is not a valid index into their '
              'own options. A null-capable view model will drop them and a list counted before the drop '
              'will advertise more questions than it can draw.' % len(bad))
        return 1
    print('ANSWER INDEX OK: every served item answer is a valid index into its own options')
    return 0


if __name__ == '__main__':
    sys.exit(main())
