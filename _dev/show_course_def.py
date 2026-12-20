#!/usr/bin/env python3
"""Show the app chunk's own course definition around each mention of the course name."""
import sys

APP = '/downloads/z299/assets/app-8caec67935ec9a32.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    pos = -1
    n = 0
    while True:
        pos = s.find('Clinical Hematology course', pos + 1)
        if pos < 0:
            break
        n += 1
        print('=== occurrence %d at %d ===' % (n, pos))
        print(s[max(0, pos - 700):pos + 1100])
        print()
    print('total', n)


if __name__ == '__main__':
    sys.exit(main())
