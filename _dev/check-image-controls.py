#!/usr/bin/env python3
"""Serving/build gate for image keys that must not be served.

Usage:
  python3 check-image-controls.py keys.txt            # one image key per line
  python3 check-image-controls.py module.json          # any JSON; every string that looks like an image key is checked
  python3 check-image-controls.py --list               # print the refuse list

Exit 1 if any identifiers_present key is present, 0 otherwise.
Institution labels and published faces are printed as records and do not fail.
"""
import json, re, sys, os

CTRL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'image-key-controls.json')
KEY = re.compile(r'\b(?:ash:\d+:\d+|bca:[^"\s,]+|bly:[^"\s,]+|bmy:[^"\s,]+|morph/[^"\s,]+)\b')

def load():
    d = json.load(open(CTRL))
    return d, {k: v for k, v in d['keys'].items()}

def main(argv):
    d, keys = load()
    if '--list' in argv:
        for k, v in keys.items():
            if v['class'] == 'identifiers_present':
                print(k)
        return 0
    if len(argv) < 2:
        print('usage: check-image-controls.py <keys.txt|module.json> [--list]', file=sys.stderr)
        return 2
    path = argv[1]
    raw = open(path, encoding='utf-8', errors='replace').read()
    found = set()
    if path.endswith('.json'):
        try:
            def walk(o):
                if isinstance(o, str):
                    found.update(KEY.findall(o))
                elif isinstance(o, dict):
                    for k, v in o.items():
                        walk(k); walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(json.loads(raw))
        except Exception:
            found.update(KEY.findall(raw))
    else:
        found.update(x.strip() for x in raw.splitlines() if x.strip())
    refuse = sorted(k for k in found if keys.get(k, {}).get('class') == 'identifiers_present')
    record = sorted(k for k in found if keys.get(k, {}).get('class') in ('institution_label', 'published_face'))
    for k in record:
        print('RECORD %s %s' % (keys[k]['class'], k))
    for k in refuse:
        print('REFUSE %s %s: %s' % (k, keys[k]['class'], keys[k]['reason'][:160]))
    print('checked %d keys against %d controlled keys; %d refused, %d recorded'
          % (len(found), len(keys), len(refuse), len(record)))
    return 1 if refuse else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
