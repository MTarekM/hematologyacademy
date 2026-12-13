#!/usr/bin/env python3
"""How does the app treat an item marked derived:true?"""
import sys

APP = '/downloads/z299/assets/app-8caec67935ec9a32.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    print('occurrences of "derived":', s.count('derived'))
    pos = -1
    n = 0
    while True:
        pos = s.find('derived', pos + 1)
        if pos < 0:
            break
        n += 1
        print('=== %d at %d ===' % (n, pos))
        print(s[max(0, pos - 400):pos + 400])
        print()
        if n >= 8:
            break


if __name__ == '__main__':
    sys.exit(main())
