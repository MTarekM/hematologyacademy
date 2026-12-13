#!/usr/bin/env python3
"""Which object renders a morphology card, and what is the compiled lookup array?

Finds every place the app reads k/o/l for an image, names the store each one comes from, and looks
for the large compiled array the image-bank lane says holds 6,817 ids.
"""
import re
import sys

APP = '/downloads/z299/assets/app-cea1ec7fdd698f66.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    print('=== places k, o and l are read together ===')
    for m in re.finditer(r'k:\s*\w+\.k\s*,\s*o:\s*\w+\.o\s*,\s*l:\s*\w+\.l', s):
        i = m.start()
        print('--- at %d' % i)
        print(s[max(0, i - 500):i + 200].replace('\n', ' '))
        print()
    print('=== ashIndex references ===')
    for m in re.finditer(r'ashIndex|ashindex', s):
        i = m.start()
        print('--- at %d: %s' % (i, s[max(0, i - 200):i + 260].replace('\n', ' ')))
        print()
    print('=== long numeric arrays (candidate compiled lookup) ===')
    for m in re.finditer(r'\[(?:\s*-?\d+\s*,){2000,}\s*-?\d+\s*\]', s):
        txt = m.group(0)
        n = txt.count(',') + 1
        print('array at %d with %d elements, head: %s' % (m.start(), n, txt[:120]))


if __name__ == '__main__':
    sys.exit(main())
