#!/usr/bin/env python3
"""Does the app apply the derived filter to the Morphology banks, and how are week tabs built?"""
import re
import sys

APP = '/downloads/z299/assets/app-8caec67935ec9a32.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    for key in ('ch-30', 'ch-25', 'hematomorph', 'wk-'):
        i = s.find(key)
        print('=== %s at %s ===' % (key, i))
        if i > 0:
            print(s[max(0, i - 300):i + 500].replace('\n', ' '))
        print()
    # every place a derived filter is applied
    hits = [m.start() for m in re.finditer(r'filter\([^)]{0,40}derived', s)]
    print('derived filters:', len(hits))
    for i in hits:
        print('   ...', s[max(0, i - 160):i + 120].replace('\n', ' '))


if __name__ == '__main__':
    sys.exit(main())
