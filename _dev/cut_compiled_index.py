#!/usr/bin/env python3
"""Is the store's morph/ashindex used by the app at all, and cut the index from the object it does use.

The app renders an ASH morphology figure by joining the question's id into the COMPILED array io and
slicing the packed figure at [o, o+l] from pack k. So the compiled array is the coordinate space that
draws pixels. This cuts the index from it, and reports whether the store copy is referenced anywhere.
"""
import argparse, csv, json, re, sys

APP = '/downloads/z299/assets/app-cea1ec7fdd698f66.js'
COMPILED = '/tmp/compiled_ashindex.json'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/downloads')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    app = open(APP, encoding='utf-8', errors='replace').read()
    for needle in ('morph/ashindex', 'ashIndex', 'window.__D["morph/ashindex"]'):
        print('app references to %-26s %d' % (needle, app.count(needle)))

    rows = json.load(open(COMPILED))
    out = []
    for r in rows:
        c = r.get('c') or []
        out.append({'image_id': str(r.get('id')),
                    'collection': (c[0] if c else ''),
                    'collection_2': (c[1] if len(c) > 1 else ''),
                    'collection_3': (c[2] if len(c) > 2 else ''),
                    'k': r.get('k', ''), 'o': r.get('o', ''), 'l': r.get('l', ''),
                    'u': r.get('u', '')})
    print('\ncompiled rows %d | with k %d | with u %d'
          % (len(out), sum(1 for r in out if str(r['k']) != ''), sum(1 for r in out if r['u'])))
    if a.write:
        p = '%s/image-bank-compiled-index-z475.csv' % a.out
        with open(p, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=['image_id', 'collection', 'collection_2',
                                               'collection_3', 'k', 'o', 'l', 'u'])
            w.writeheader()
            w.writerows(out)
        print('written %s (%d rows)' % (p, len(out)))
    else:
        print('dry run: nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
