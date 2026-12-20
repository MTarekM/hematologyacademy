#!/usr/bin/env python3
"""Cut the image-bank extract: collection, stable question key, image locator k/o/l, external link u.

Two tables, because two different populations exist and merging them would invent rows:

  ash-image-index.csv     one row per ASH Image Bank entry in the served build: the image id, its
                          collection path, the locator fields k, o and l, and the external link u.
                          This is the only store in the build that carries k, o and l at all.
  image-question-rows.csv one row per QUESTION in the build that references an image: which
                          collection the question belongs to, its stable key within that collection,
                          the image locator string the row carries, and - where the copy map names
                          one - the ASH image id joined back to the index.

Nothing else is written: no stems, no answers, no options, no user data.

usage: cut_image_extract.py [--out DIR] [--write]
"""
import argparse, base64, collections, csv, gzip, hashlib, json, os, re, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def blobs():
    meta = json.load(open(ROOT + '/meta.json'))
    groups = collections.defaultdict(list)
    for x in meta['files']:
        groups[x['k']].append(x)
    out = {}
    for k, ps in groups.items():
        try:
            buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
            out[k] = json.loads(gzip.decompress(buf))
        except Exception:
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/downloads')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    bs = blobs()
    d, s, x = bs.get('d', {}), bs.get('s', {}), bs.get('x', {})
    index = d.get('morph/ashindex', {}).get('ashIndex', [])
    print('ASH image index rows: %d' % len(index))

    meta_sha = hashlib.sha256(open(ROOT + '/meta.json', 'rb').read()).hexdigest()
    build = re.search(r'ha-build" content="(z\d+)"', open(ROOT + '/index.html', encoding='utf-8').read()).group(1)
    print('build %s, meta.json sha %s' % (build, meta_sha[:16]))

    # index rows
    idx_rows = []
    for r in index:
        idx_rows.append({'collection': ' / '.join(r.get('c') or []),
                         'image_id': r.get('id', ''),
                         'k': r.get('k', ''), 'o': r.get('o', ''), 'l': r.get('l', ''),
                         'u': r.get('u', '')})
    print('index rows cut: %d | with k=%d o=%d l=%d u=%d'
          % (len(idx_rows), sum(1 for r in idx_rows if r['k'] != ''),
             sum(1 for r in idx_rows if r['o'] != ''), sum(1 for r in idx_rows if r['l'] != ''),
             sum(1 for r in idx_rows if r['u'] != '')))

    # the copy map that links a morphology question's image key to an ASH image id
    copymap = {}
    p = '/downloads/ash-image-copies-morph-images.json'
    if os.path.exists(p):
        for e in json.load(open(p, encoding='utf-8')).get('entries', []):
            m = re.search(r'/image/(\d+)', str(e.get('url', '')))
            if m and e.get('entry'):
                copymap[str(e['entry'])] = m.group(1)
    print('image-key to ASH image id map: %d entries' % len(copymap))

    by_id = {str(r.get('id')): r for r in index}
    q_rows = []

    def add_q(collection, rows, key_of):
        for r in rows:
            img = str(r.get('image') or '')
            ash_id = copymap.get(img, '')
            idx = by_id.get(ash_id, {})
            q_rows.append({'collection': collection, 'question_key': key_of(r),
                           'image_locator': img, 'ash_image_id': ash_id,
                           'k': idx.get('k', ''), 'o': idx.get('o', ''), 'l': idx.get('l', ''),
                           'u': idx.get('u', '') or (idx.get('u') or '')})

    add_q('morph/questions', s.get('morph/questions', {}).get('morphQuestions', []),
          lambda r: 'morph/questions:%s' % r.get('n'))
    def first_list(v):
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            for vv in v.values():
                if isinstance(vv, list):
                    return vv
        return []

    add_q('morph/deck', first_list(s.get('morph/deck')), lambda r: 'morph/deck:%s' % r.get('n'))
    add_q('morph/deck2', first_list(s.get('morph/deck2')), lambda r: 'morph/deck2:%s' % r.get('n'))
    print('question rows carrying an image: %d (ash joined %d)'
          % (len(q_rows), sum(1 for r in q_rows if r['ash_image_id'])))

    if not a.write:
        print('\ndry run: nothing written')
        return 0

    p1 = os.path.join(a.out, 'image-bank-ash-index-%s.csv' % build)
    with open(p1, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['collection', 'image_id', 'k', 'o', 'l', 'u'])
        w.writeheader()
        w.writerows(idx_rows)
    p2 = os.path.join(a.out, 'image-bank-question-rows-%s.csv' % build)
    with open(p2, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['collection', 'question_key', 'image_locator',
                                           'ash_image_id', 'k', 'o', 'l', 'u'])
        w.writeheader()
        w.writerows(q_rows)
    print('written %s (%d rows)' % (p1, len(idx_rows)))
    print('written %s (%d rows)' % (p2, len(q_rows)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
