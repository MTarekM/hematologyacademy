#!/usr/bin/env python3
"""Find and extract the app's compiled ashIndex array (variable io) and compare it to the store's.

The app resolves its morphology browse list from a compiled array, not from the store key this lane
extracted from. If the two carry the same ids with different k/o/l triples, the reports have two
coordinate spaces and must pick one deliberately.
"""
import json, re, sys

APP = '/downloads/z299/assets/app-cea1ec7fdd698f66.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'\bio\s*=', s):
        i = m.start()
        head = s[i:i + 200]
        print('=== io= at %d ===' % i)
        print(head.replace('\n', ' '))
        print()
    # try to locate the array start after the assignment
    m = re.search(r'\bio\s*=\s*(\[|\{)', s)
    if not m:
        print('no array assignment found')
        return
    start = m.start(1)
    depth = 0
    i = start
    in_str = False
    esc = False
    while i < len(s):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch in '[{':
                depth += 1
            elif ch in ']}':
                depth -= 1
                if depth == 0:
                    break
        i += 1
    blob = s[start:i + 1]
    print('compiled array text length %d' % len(blob))
    try:
        data = json.loads(blob)
    except Exception as e:
        print('not plain JSON:', e)
        return
    print('parsed type %s, len %s' % (type(data).__name__, len(data)))
    if isinstance(data, list) and data:
        print('first row:', json.dumps(data[0])[:220])
    json.dump(data, open('/tmp/compiled_ashindex.json', 'w'))
    print('written /tmp/compiled_ashindex.json')


if __name__ == '__main__':
    sys.exit(main())
