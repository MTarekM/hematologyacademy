#!/usr/bin/env python3
"""Show the app's course-tab resolver Xe() and how a tab's questions are produced."""
import re
import sys

APP = '/downloads/z299/assets/app-8caec67935ec9a32.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    for pat in (r'function Xe\(', r'Xe\s*=', r'function XeRaw', r'ch-\+'):
        for m in re.finditer(pat, s):
            i = m.start()
            print('=== %s at %d ===' % (pat, i))
            print(s[i:i + 900])
            print()
            break


if __name__ == '__main__':
    sys.exit(main())
