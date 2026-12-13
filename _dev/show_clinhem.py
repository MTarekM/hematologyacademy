#!/usr/bin/env python3
"""How does the app resolve track 'clinhem' and its ch-* banks?"""
import re
import sys

APP = '/downloads/z299/assets/app-8caec67935ec9a32.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    print('occurrences of clinhem:', s.count('clinhem'))
    pos = -1
    n = 0
    while True:
        pos = s.find('clinhem', pos + 1)
        if pos < 0:
            break
        n += 1
        print('=== %d at %d ===' % (n, pos))
        print(s[max(0, pos - 500):pos + 700])
        print()
        if n >= 6:
            break


if __name__ == '__main__':
    sys.exit(main())
